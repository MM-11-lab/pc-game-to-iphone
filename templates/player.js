import { launchGameRuntime, dispatchSyntheticKey } from "./js/runtime.js";
import { createPlaybackAudioContext } from "./js/audio_bridge.js";
import { game } from "./game.js";
const id = (s) => document.getElementById(s),
  canvas = id("canvas"),
  block = 2097152,
  cache = new Map();
async function getPart(path) {
  if (cache.has(path)) {
    const v = cache.get(path);
    cache.delete(path);
    cache.set(path, v);
    return v;
  }
  if (cache.size >= 10) cache.delete(cache.keys().next().value);
  const result = fetch(path)
    .then((r) => {
      if (!r.ok) throw Error("缺少资源 " + path);
      return r.arrayBuffer();
    })
    .catch((e) => {
      cache.delete(path);
      throw e;
    });
  cache.set(path, result);
  return result;
}
function localFile(name, item) {
  const { size, chunks } = item;
  async function read(a = 0, b = size) {
    const start = Math.max(0, a),
      stop = Math.min(size, b);
    const out = new Uint8Array(Math.max(0, stop - start));
    for (let p = start; p < stop; ) {
      const idx = Math.floor(p / block),
        begin = idx * block;
      const chunk = await getPart(chunks[idx]),
        n = Math.min(stop, begin + block) - p;
      if (chunk.byteLength !== Math.min(block, size - begin))
        throw Error("资源损坏 " + chunks[idx]);
      out.set(new Uint8Array(chunk, p - begin, n), p - start);
      p += n;
    }
    return out.buffer;
  }
  return {
    name,
    size,
    arrayBuffer: () => read(),
    slice: (a, b) => ({ size: b - a, arrayBuffer: () => read(a, b) }),
  };
}
let rt,
  timer,
  busy = false;
function status(t) {
  const el = id("status");
  el.textContent = t;
  el.hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => (el.hidden = true), 2600);
}
function fail(e) {
  console.error(e);
  id("intro").hidden = false;
  id("go").textContent = "重新载入";
  id("go").disabled = false;
  id("go").onclick = () => location.reload();
  id("info").textContent = String(e).slice(0, 160);
}
// Slot 1 is user-controlled. Reserve slot 9 for graphics recovery only.
const recoveryKey = game.saveKey + "-graphics-recovery-v1";
let recovering = false,
  restore = false,
  writesFailed = false,
  session = null;
try {
  session = window.sessionStorage;
  restore = session.getItem(recoveryKey) === "saved";
} catch {}
if (restore) {
  id("go").textContent = "恢复游戏";
  id("info").textContent = "画面已重置，点击继续上次的进度。";
}
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
function syncProblem() {
  writesFailed = true;
  status("存档写入失败，请检查可用空间");
}
function regainSound() {
  if (!document.hidden && !recovering) {
    if (useMedia && rt) mediaPlayback();
    rt?.unlockAudio();
  }
}
for (const type of ["pageshow", "focus", "keydown", "pointerdown", "touchend"])
  window.addEventListener(type, regainSound, true);
async function recoverGraphics() {
  if (recovering) return;
  recovering = true;
  const intro = id("intro"),
    go = id("go"),
    message = id("info");
  id("bar").hidden = true;
  intro.hidden = false;
  go.disabled = true;
  go.textContent = "正在保留进度…";
  message.textContent = "游戏画面中断，正在准备恢复。";
  let ready = false;
  try {
    if (document.hidden)
      await new Promise((r) => {
        function visible() {
          if (!document.hidden) {
            document.removeEventListener("visibilitychange", visible);
            r();
          }
        }
        document.addEventListener("visibilitychange", visible);
        visible();
      });
    for (let i = 0; i < 32 && (!rt || busy); i++) await wait(160);
    if (!rt || busy || !session) throw Error("not ready");
    writesFailed = false;
    const result = await rt.quicksaveSave(9);
    if (result.ok) {
      await rt.syncSaves();
      if (!writesFailed) {
        session.setItem(recoveryKey, "saved");
        ready = true;
      }
    }
  } catch (e) {
    console.warn("recovery", String(e).slice(0, 120));
  }
  if (ready) {
    go.textContent = "重新载入";
    message.textContent = "已保留临时进度，原快存不变。";
  } else {
    go.textContent = "重新载入";
    message.textContent = "未能保留临时进度。重进后请读取已有存档。";
  }
  go.onclick = () => location.reload();
  go.disabled = false;
  if (ready && !document.hidden) location.reload();
}
async function loadRecovery() {
  id("go").textContent = "正在恢复…";
  try {
    await wait(800);
    const result = await rt.quicksaveLoad(9);
    if (result.ok) {
      session.removeItem(recoveryKey);
      status("已恢复中断前的进度");
      return;
    }
  } catch {}
  try {
    session?.removeItem(recoveryKey);
  } catch {}
  status("恢复失败，请读取已有存档");
}

const mediaButton = id("media");
mediaButton.disabled = false;
if (restore) mediaButton.textContent = "有声恢复";
let useMedia = false;
function mediaPlayback() {
  try {
    if (!navigator.audioSession) return false;
    if (navigator.audioSession.type !== "playback")
      navigator.audioSession.type = "playback";
    return navigator.audioSession.type === "playback";
  } catch {
    return false;
  }
}
mediaButton.onclick = () => {
  useMedia = true;
  id("go").click();
};
id("go").disabled = false;
id("go").onclick = async () => {
  mediaButton.hidden = true;
  if (useMedia && !mediaPlayback()) status("如没有声音，请关闭手机静音模式");
  id("go").disabled = true;
  id("go").textContent = "正在载入…";
  try {
    const ac = createPlaybackAudioContext(undefined, { sampleRate: 44100 });
    ac?.resume().catch(() => {});
    const files = await (await fetch("files.json")).json();
    const fileMap = new Map(
      Object.entries(files).map(([k, v]) => [k, localFile(k, v)]),
    );

    rt = await launchGameRuntime({
      game,
      fileMap,
      canvas,
      launchOptions: { audioContext: ac, encoding: game.encoding },
      onLog: (l, t) => l === "error" && console.error(String(t).slice(0, 300)),
      onStatus: (t) => console.log(t),
      onSyncError: syncProblem,
      onContextLost: recoverGraphics,
      onExit: () => fail("游戏已退出"),
    });
    if (restore) await loadRecovery();
    if (recovering) return;
    id("intro").hidden = true;
    id("bar").hidden = false;
    canvas.focus();
  } catch (e) {
    fail(e);
  }
};
document.addEventListener("contextmenu", (e) => e.preventDefault());

id("menu").onclick = () => {
  for (const key of ["ok", "save", "load"]) id(key).hidden = !id(key).hidden;
};
id("ok").onclick = () => {
  canvas.focus();
  dispatchSyntheticKey(canvas, "Enter", "Enter", 13, true);
  setTimeout(
    () => dispatchSyntheticKey(canvas, "Enter", "Enter", 13, false),
    180,
  );
};
id("back").onclick = () => {
  canvas.focus();
  const r = canvas.getBoundingClientRect();
  const fire = (down) =>
    canvas.dispatchEvent(
      new MouseEvent(down ? "mousedown" : "mouseup", {
        bubbles: true,
        cancelable: true,
        clientX: r.x + r.width / 2,
        clientY: r.y + r.height / 2,
        button: 2,
        buttons: down ? 2 : 0,
      }),
    );
  fire(true);
  setTimeout(() => fire(false), 180);
};
let confirmAction = "",
  until = 0;
for (const act of ["save", "load"])
  id(act).onclick = async () => {
    if (busy || !rt) return;
    if (confirmAction !== act || Date.now() > until) {
      confirmAction = act;
      until = Date.now() + 2600;
      status(
        act === "save"
          ? "再点一次快存，将覆盖快存位"
          : "再点一次快读，将返回快存点",
      );
      return;
    }
    confirmAction = "";
    busy = true;
    writesFailed = false;
    try {
      const save = act === "save";
      const res = await (save ? rt.quicksaveSave(1) : rt.quicksaveLoad(1));
      if (save) await rt.syncSaves();
      if (writesFailed) return;
      status(
        res.ok
          ? save
            ? "快存完成"
            : "已读取快存"
          : "当前无法操作，请使用游戏内存档",
      );
      console.log("quick", act, JSON.stringify(res).slice(0, 160));
    } catch (e) {
      status("请使用游戏内存档");
    } finally {
      busy = false;
      canvas.focus();
    }
  };
