"""Local, no execution. Inspect a tree/ZIP, or build and check 2 MiB resource sets."""

import argparse
import hashlib
import json
import os
import stat
import sys
import unicodedata
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile

BLOCK = 2 * 1024 * 1024


def check_name(n):
    if (
        not isinstance(n, str)
        or not n
        or "\\" in n
        or ":" in n
        or any(x in ("", ".", "..") for x in n.split("/"))
        or any(ord(c) < 32 for c in n)
    ):
        raise ValueError(f"不安全的相对路径 {n!r}")
    return n


def fold(s):
    return unicodedata.normalize("NFC", s).casefold()


def tree(root):
    def failed(e):
        raise e

    for base, dirs, files in os.walk(root, onerror=failed):
        for name in dirs + files:
            p = Path(base) / name
            if p.is_symlink():
                raise ValueError(f"请先确认并隔离符号链接 {p}")
        for name in files:
            p = Path(base) / name
            if not p.is_file():
                raise ValueError(f"非常规文件 {p}")
            yield p.relative_to(root).as_posix()


def inspect(names):
    groups, hits = {}, []
    for n in names:
        p = PurePosixPath(n)
        group = groups.setdefault(str(p.parent), set())
        group.add(p.name.lower())
    for d, g in sorted(groups.items()):

        def add(engine, clue, directory=d):
            hits.append({"directory": directory, "candidate": engine, "evidence": clue})

        suffixes = {PurePosixPath(s).suffix for s in g}
        if "unityplayer.dll" not in g and "globalgamemanagers" in g:
            add("Unity", ["globalgamemanagers"])
        if "alicestart.ini" in g or ".ain" in suffixes and ".afa" in suffixes:
            add(
                "AliceSoft System 4",
                sorted((g & {"alicestart.ini"}) | (suffixes & {".ain", ".afa"})),
            )
        if "system39.ini" in g or ".ald" in suffixes:
            add(
                "AliceSoft 旧版，核对 System 3.x",
                sorted((g & {"system39.ini"}) | (suffixes & {".ald"})),
            )
        if ".xp3" in suffixes:
            add("KiriKiri 候选", [".xp3"])
        if suffixes & {".rpy", ".rpyc", ".rpa"} or "renpy" in g:
            add(
                "Ren’Py 候选",
                sorted((g & {"renpy"}) | (suffixes & {".rpy", ".rpyc", ".rpa"})),
            )
        for sig, engine in [
            ("rpg_core.js", "RPG Maker MV"),
            ("rmmz_core.js", "RPG Maker MZ"),
            ("xsystem4.wasm", "xsystem4 Web"),
            ("unityplayer.dll", "Unity"),
            ("index.html", "网页入口，核对依赖"),
        ]:
            if sig in g:
                add(engine, [sig])
        if "game.ini" in g and suffixes & {".rgssad", ".rgss2a", ".rgss3a"}:
            add(
                "RPG Maker RGSS，核对版本",
                sorted(suffixes & {".rgssad", ".rgss2a", ".rgss3a"}),
            )
    return {
        "files": len(names),
        "candidates": hits,
        "manifests": [n for n in names if n.split("/")[-1] == "files.json"],
    }


def verify(open_file, manifest, prefix):
    def unique(items):
        obj = dict(items)
        if len(obj) != len(items):
            raise ValueError("清单键重复")
        return obj

    with open_file(check_name(manifest)) as f:
        raw = f.read(16 * 1024**2 + 1)
    if len(raw) > 16 * 1024**2:
        raise ValueError("清单过大")
    data = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(data, dict) or not data:
        raise ValueError("清单为空或格式不符")
    total = count = 0
    for k, v in data.items():
        check_name(k)
        if (
            not isinstance(v, dict)
            or type(v.get("size")) is not int
            or v["size"] < 0
            or not isinstance(v.get("chunks"), list)
        ):
            raise ValueError(f"清单字段错误 {k}")
        h = hashlib.sha256()
        size = 0
        for i, p in enumerate(v["chunks"]):
            path = check_name(prefix + check_name(p))
            with open_file(path) as f:
                b = f.read(BLOCK + 1)
            if len(b) != min(BLOCK, v["size"] - size) or not b:
                raise ValueError(f"分块长度不符 {path} #{i}")
            h.update(b)
            size += len(b)
            count += 1
        if size != v["size"] or h.hexdigest() != v.get("sha256"):
            raise ValueError(f"文件长度或 SHA-256 不符 {k}")
        total += size
    return {
        "manifest": manifest,
        "resources": len(data),
        "chunks": count,
        "bytes": total,
        "sha256": "OK",
    }


def pack(src, dest):
    if dest.is_symlink():
        raise ValueError("输出不能是符号链接")
    src, dest = src.resolve(strict=True), dest.resolve()
    if not src.is_dir() or dest.is_relative_to(src):
        raise ValueError("输入应为精选资源目录，输出需在其外部")
    names = sorted(check_name(n) for n in tree(src))
    if not names or len(set(map(fold, names))) != len(names):
        raise ValueError("资源目录为空或存在重名")
    dest.mkdir(exist_ok=False)
    (dest / "files").mkdir()
    result = {}
    for idx, name in enumerate(names):
        parts, size, h = [], 0, hashlib.sha256()
        with (src / name).open("rb") as f:
            while b := f.read(BLOCK):
                p = f"files/{idx:02d}_{len(parts):04d}.bin"
                with (dest / p).open("xb") as out:
                    out.write(b)
                parts.append(p)
                h.update(b)
                size += len(b)
        result[name] = {
            "id": idx,
            "size": size,
            "chunks": parts,
            "sha256": h.hexdigest(),
        }
    (dest / "files.json").write_text(
        json.dumps(result, ensure_ascii=False), encoding="utf8"
    )
    return verify(lambda n: (dest / n).open("rb"), "files.json", "")


def run():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="mode", required=True)
    for cmd in ("scan", "verify", "pack"):
        p = sub.add_parser(cmd)
        p.add_argument("input", type=Path)
        if cmd == "pack":
            p.add_argument(
                "output", type=Path, help="new resource folder outside input"
            )
        if cmd == "verify":
            p.add_argument(
                "--manifest", default="files.json", help="path from folder/ZIP root"
            )
            p.add_argument(
                "--root", default="", help="base for chunk paths from folder/ZIP root"
            )
    args = ap.parse_args()
    src = args.input.resolve(strict=True)
    if args.mode == "pack":
        return pack(src, args.output)

    def process(names, opener):
        seen = set()
        for n in names:
            key = fold(check_name(n))
            if key in seen:
                raise ValueError(f"存在重名 {n}")
            seen.add(key)
        if args.mode == "scan":
            return inspect(names)
        prefix = check_name(args.root) + "/" if args.root else ""
        exact = set(names)

        def safe_open(n):
            if n not in exact:
                raise ValueError(f"缺失文件或大小写不符 {n}")
            return opener(n)

        return verify(safe_open, args.manifest, prefix)

    if src.is_dir():
        return process(list(tree(src)), lambda n: (src / n).open("rb"))
    with ZipFile(src) as z:
        names = []
        for i in z.infolist():
            if stat.S_ISLNK(i.external_attr >> 16):
                raise ValueError("ZIP 内含符号链接")
            if i.is_dir():
                check_name(i.filename[:-1])
            else:
                names.append(i.filename)
        return process(names, z.open)


if __name__ == "__main__":
    try:
        print(json.dumps(run(), indent=2, ensure_ascii=False))
    except (ValueError, TypeError, OSError, BadZipFile, RuntimeError) as e:
        sys.exit(f"检查未完成 {e}")
