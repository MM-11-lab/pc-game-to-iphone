"""Run without a game, a network connection or third-party Python packages."""

import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import game_files as gf
import system4_shell as shell


class OfflineTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / "输入"
        self.src.mkdir()
        self.out = self.root / "web"
        (self.src / "AliceStart.ini").write_bytes(b"ini")
        (self.src / "test.ain").write_bytes(b"a" * gf.BLOCK + b"z")

    def cli(self, *args, fail=False):
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS / "game_files.py"), *args],
            capture_output=True,
            check=False,
            text=True,
        )
        self.assertEqual(proc.returncode != 0, fail, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        if not fail:
            return json.loads(proc.stdout)
        return None

    def test_scan_multiple_games(self):
        archive = self.root / "games.zip"
        with zipfile.ZipFile(archive, "w") as z:
            for name in [
                "One/js/rpg_core.js",
                "Two/js/rmmz_core.js",
                "Other/UnityPlayer.dll",
                "Other/Manual/index.html",
            ]:
                z.writestr(name, b"")
        hits = {h["candidate"] for h in self.cli("scan", archive)["candidates"]}
        self.assertTrue({"RPG Maker MV", "RPG Maker MZ", "Unity"} <= hits)
        self.assertEqual(
            self.cli("scan", self.src)["candidates"][0]["candidate"],
            "AliceSoft System 4",
        )

    def test_roundtrip_and_zip_prefix(self):
        report = self.cli("pack", self.src, self.out)
        self.assertEqual(report["chunks"], 3)
        self.assertEqual(report, self.cli("verify", self.out))
        zpath = self.root / "outer.zip"
        with zipfile.ZipFile(zpath, "w") as z:
            for f in self.out.rglob("*"):
                if f.is_file():
                    name = f.relative_to(self.out).as_posix()
                    z.write(
                        f, "Game/" + ("lang/" if name == "files.json" else "") + name
                    )
        self.assertEqual(
            self.cli(
                "verify", zpath, "--root", "Game", "--manifest", "Game/lang/files.json"
            )["bytes"],
            gf.BLOCK + 4,
        )

    def test_corruption_and_missing_chunk(self):
        gf.pack(self.src, self.out)
        f = self.out / "files/01_0001.bin"
        f.write_bytes(b"x")
        self.cli("verify", self.out, fail=True)
        f.unlink()
        self.cli("verify", self.out, fail=True)

    def test_manifest_path_escape(self):
        gf.pack(self.src, self.out)
        manifest = self.out / "files.json"
        data = json.loads(manifest.read_text(encoding="utf8"))
        data["test.ain"]["chunks"][0] = "../escape"
        manifest.write_text(json.dumps(data), encoding="utf8")
        self.cli("verify", self.out, fail=True)

    def test_reject_collisions_and_escape_in_zip(self):
        for name in ["../oops", "/abs", "bad\\path", "FILE.ain"]:
            zpath = self.root / "bad.zip"
            with zipfile.ZipFile(zpath, "w") as z:
                z.writestr("file.ain", b"")
                z.writestr(name, b"")
            self.cli("scan", zpath, fail=True)

    def test_preserve_existing_directories(self):
        self.out.mkdir()
        sentinel = self.out / "original"
        sentinel.write_bytes(b"keep")
        self.cli("pack", self.src, self.out, fail=True)
        self.cli("pack", self.src, self.src / "inside", fail=True)
        self.assertEqual(sentinel.read_bytes(), b"keep")
        self.assertFalse((self.src / "inside").exists())

    def test_runtime_layout_and_escaping(self):
        runtime = self.root / "runtime"
        for name in (*shell.REQUIRED, shell.CJK[0], "other.txt"):
            f = runtime / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b"\0asm\1\0\0\0" if name.endswith(".wasm") else b"fixture")

        def build(key):
            return shell.build(
                runtime, self.src, self.out, key, "<Test> @@H@@", "800x600", "auto"
            )

        with self.assertRaises(ValueError):
            build("../save")
        save = self.src / "test.asd"
        save.write_bytes(b"private")
        with self.assertRaises(ValueError):
            build("game01")
        save.unlink()
        self.assertTrue(build("game01")["requires_playtest"])
        page = (self.out / "index.html").read_text(encoding="utf8")
        self.assertIn("&lt;Test&gt; @@H@@", page)
        self.assertIn('width="800" height="600"', page)
        self.assertNotIn("@@VW", page)
        self.assertFalse((self.out / "other.txt").exists())
        self.assertIn("game01", (self.out / "game.js").read_text(encoding="utf8"))
