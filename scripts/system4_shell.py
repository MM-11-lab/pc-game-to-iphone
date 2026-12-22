"""Build a local System 4 test folder from a trusted AliceHub web build."""

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path

from game_files import pack, tree

ROOT = Path(__file__).resolve().parents[1]
MODULES = (
    "runtime",
    "asset_cache",
    "detect",
    "audio_bridge",
    "i18n",
    "lazyfs",
    "storage",
    "zip",
)
REQUIRED = tuple("js/" + m + ".js" for m in MODULES) + (
    "engines/xsystem4.js",
    "engines/xsystem4.wasm",
    "assets/fonts/MTLc3m.ttf",
)
CJK = ("assets/fonts/NotoSansCJK-Regular.ttc", "assets/fonts/HanaMinA.ttf")
NOTICES = (
    "LICENSE",
    "LICENSE.txt",
    "assets/fonts/MTLc3m.txt",
    "assets/fonts/Noto-LICENSE.txt",
    "assets/fonts/NotoSansCJK-Regular.license",
    "assets/fonts/HanaMinA.license",
)
EXCLUDE = {
    ".exe",
    ".dll",
    ".bat",
    ".cmd",
    ".com",
    ".asd",
    ".vsf",
    ".sav",
    ".rmmzsave",
    ".rpgsave",
    ".ipa",
    ".zip",
    ".7z",
    ".rar",
    ".sh",
    ".js",
    ".py",
    ".html",
}


def runtime_files(root):
    names = set(tree(root))
    for name in REQUIRED:
        if name not in names or not (root / name).stat().st_size:
            raise ValueError("missing runtime file " + name)
    with (root / "engines/xsystem4.wasm").open("rb") as f:
        if f.read(8) != b"\x00asm\x01\x00\x00\x00":
            raise ValueError("invalid WASM header")
    if not any(p in names and (root / p).stat().st_size for p in CJK):
        raise ValueError("include a compatible CJK font in assets/fonts")
    return list(REQUIRED) + [p for p in CJK + NOTICES if p in names]


def build(runtime, src, dst, key, title, size, encoding):
    runtime, src = runtime.resolve(strict=True), src.resolve(strict=True)
    if dst.is_symlink() or dst.exists():
        raise ValueError("choose a new output folder")
    dst = dst.resolve()
    if not runtime.is_dir() or not src.is_dir():
        raise ValueError("supply two input directories")
    if any(
        x.is_relative_to(y)
        for x, y in ((runtime, src), (src, runtime), (dst, runtime), (dst, src))
    ):
        raise ValueError("keep runtime, staged game and output separate")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{2,63}", key):
        raise ValueError("use a unique 3–64 character save key, e.g. example_01")
    if not re.fullmatch(r"[1-9][0-9]{1,3}x[1-9][0-9]{1,3}", size):
        raise ValueError("supply the native canvas size, e.g. 1024x768")
    w, h = map(int, size.split("x"))
    files = runtime_files(runtime)
    names = list(tree(src))
    ini = [n for n in names if n.lower() == "alicestart.ini"]
    ain = [n for n in names if "/" not in n and n.lower().endswith(".ain")]
    if len(ini) != 1 or len(ain) != 1:
        raise ValueError(
            "expected AliceStart.ini and one main .ain at the resource root"
        )
    for n in names:
        if Path(n).suffix.lower() in EXCLUDE or any(
            part.startswith(".") or part.lower() in ("save", "saves", "savedata")
            for part in Path(n).parts
        ):
            raise ValueError("remove non-resource or personal file from staging: " + n)
    config = {
        "engine": "xsystem4",
        "saveKey": key,
        "activeIni": ini[0],
        "codeFile": ain[0],
        "encoding": encoding,
        "title": title,
    }
    fields = {
        "TITLE": html.escape(title),
        "W": str(w),
        "H": str(h),
        "VW": f"{100 * w / h:.6f}",
    }
    template = (ROOT / "templates/index.html").read_text(encoding="utf8")
    page = re.sub(r"@@([A-Z]+)@@", lambda m: fields[m[1]], template)
    result = pack(src, dst)
    for name in files:
        (dst / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(runtime / name, dst / name)
    shutil.copyfile(ROOT / "LICENSE", dst / "LICENSE-launcher.txt")
    shutil.copyfile(ROOT / "templates/player.js", dst / "player.js")
    (dst / "game.js").write_text(
        "export const game = " + json.dumps(config) + ";\n", encoding="utf8"
    )
    (dst / "index.html").write_text(page, encoding="utf8")
    return {"verified": result, "runtime_files": len(files), "requires_playtest": True}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("runtime", type=Path, help="trusted AliceHub dist-web directory")
    ap.add_argument("resources", type=Path, help="staged game data only")
    ap.add_argument("output", type=Path, help="new folder outside both inputs")
    ap.add_argument("--key", required=True, help="unique stable save namespace")
    ap.add_argument("--title", required=True)
    ap.add_argument("--size", required=True, help="native resolution e.g. 1024x768")
    ap.add_argument(
        "--encoding", choices=["auto", "sjis", "gbk", "utf8"], default="auto"
    )
    args = ap.parse_args()
    print(
        json.dumps(
            build(
                args.runtime,
                args.resources,
                args.output,
                args.key,
                args.title,
                args.size,
                args.encoding,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as e:
        sys.exit(str(e))
