"""Download verified Blender files from the public r03 release. Python 3.9+."""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
URL = "https://github.com/muomuomuoyu/jianxiu-architecture/releases/download/r03/"
MODELS = "002 003 005 006 009 010 013 014 015 016 017 018".split()
REFS = ["001", "104"]
BLOCK = 1024 * 1024
ATTEMPTS = 5


def local(relative):
    """Reject ambiguous names and directory redirects including Windows junctions."""
    path = ROOT
    for part in relative.split("/"):
        if (not part or part.endswith((" ", ".")) or
                re.search(r'[\\:\x00-\x1f*?"<>|]', part)):
            raise ValueError("Invalid asset path")
        path = path / part
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("Symlink or reparse point in asset path")
    if not path.resolve().is_relative_to(ROOT):
        raise ValueError("Outside checkout")
    return path


def manifest():
    rows = json.loads(local("assets.json").read_text(encoding="utf-8-sig"))
    data = {}
    groups = {"R03": MODELS, "R02": MODELS, "LIB": REFS, "V14": REFS}
    expected = {f"{g}-{k}.blend" for g in groups for k in groups[g]}
    for row in rows:
        name = row["name"]
        if name not in expected or name in data:
            raise ValueError("Unexpected or duplicate release asset")
        group, code = name[:3], name[4:7]
        rel = row["path"]
        if group == "LIB":
            valid = rel == f"新版本开发/主要建筑重构_R03/构件库/{code}.blend"
        else:
            folder = "天剑殿与藏经阁_写实精修_V14" if group == "V14" else "主要建筑重构_" + group
            valid = (rel.startswith(f"新版本开发/{folder}/{code} ") and
                     rel.endswith(" " + group + ".blend") and rel.count("/") == 2)
        if (not valid or type(row["size"]) is not int or row["size"] <= 0 or
                not re.fullmatch("[0-9a-f]{64}", row["sha256"])):
            raise ValueError("Invalid entry " + name)
        data[name] = row
    if data.keys() != expected:
        raise ValueError("Incomplete R03 manifest")
    return data


class Packs:
    """Verified byte ranges shared by several large release assets."""

    def __init__(self, assets):
        spec = json.loads(local("packs.json").read_text(encoding="utf-8-sig"))
        self.packs = spec["packs"]
        self.files = spec["files"]
        self.ready = {}
        if not isinstance(self.packs, list) or not isinstance(self.files, dict):
            raise ValueError("Invalid packs.json")
        names = set()
        for pack in self.packs:
            name = pack["name"]
            if (not re.fullmatch(r"r03-[0-9]{3}\.bin", name) or name in names
                    or type(pack["size"]) is not int or pack["size"] <= 0
                    or not re.fullmatch("[0-9a-f]{64}", pack["sha256"])):
                raise ValueError("Invalid or duplicate pack in packs.json")
            names.add(name)
        for name, spans in self.files.items():
            if name not in assets or not isinstance(spans, list):
                raise ValueError("Unknown asset or invalid ranges in packs.json")
            total = 0
            for span in spans:
                if (not isinstance(span, list) or len(span) != 3
                        or any(type(n) is not int for n in span)):
                    raise ValueError("Invalid range for " + name)
                index, start, length = span
                if (not 0 <= index < len(self.packs) or start < 0 or length <= 0
                        or start + length > self.packs[index]["size"]):
                    raise ValueError("Out-of-bounds pack range for " + name)
                total += length
            if total != assets[name]["size"]:
                raise ValueError("Total packed size mismatch for " + name)

    def ensure(self, index):
        if index in self.ready:
            return
        pack = self.packs[index]
        rel = ".cache/" + pack["name"]
        path = local(rel)
        if path.exists():
            if not valid(path, pack):
                raise RuntimeError(f"Bad cache file {rel}. Move it aside and rerun.")
            print("REUSE", rel, flush=True)
        else:
            print("GET", rel, flush=True)
            install(pack, path, None)
        self.ready[index] = path

    def assemble(self, row, part):
        spans = self.files[row["name"]]
        for index in dict.fromkeys(i for i, _, _ in spans):
            self.ensure(index)
        with part.open("wb") as out:
            for index, start, length in spans:
                with self.ready[index].open("rb") as src:
                    src.seek(start)
                    while length:
                        chunk = src.read(min(BLOCK, length))
                        if not chunk:
                            raise RuntimeError("Truncated cache file " + src.name)
                        out.write(chunk)
                        length -= len(chunk)
        if not valid(part, row):
            raise RuntimeError("Assembled file checksum mismatch for " + row["name"])


def select(data, profile, codes):
    versions = ["R03", "R02", "V14"] if profile == "full" else [profile.upper()]
    models = [row for name, row in data.items()
              if name[:3] in versions and (not codes or name[4:7] in codes)]
    if codes and set(codes) - {row["name"][4:7] for row in models}:
        raise ValueError("Unknown building code for this profile")
    work = []
    needs = {row["name"][:3] for row in models
             if row["name"][4:7] != "017" and row["name"][:3] != "V14"}
    if needs:
        for code in REFS:
            lib = data[f"LIB-{code}.blend"]
            source = local(lib["path"])
            work.append((lib, source, None))
            if "R02" in needs:
                work.append((lib, local(lib["path"].replace("_R03/", "_R02/")), source))
    work.extend((row, local(row["path"]), None) for row in models)
    return work


def valid(path, row):
    if not path.is_file() or path.stat().st_size != row["size"]:
        return False
    h = hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(BLOCK), b""):
            h.update(chunk)
    return h.hexdigest() == row["sha256"]


def transfer(row, part):
    size = row["size"]
    offset = part.stat().st_size if part.exists() else 0
    if offset >= size:
        return
    headers = {"User-Agent": "Jianxiu-Architecture/r03", "Accept-Encoding": "identity"}
    if offset:
        headers["Range"] = f"bytes={offset}-"
    # Always return to the stable release URL. The signed redirect expires.
    req = Request(URL + row["name"], headers=headers)
    with urlopen(req, timeout=90) as response:
        if response.status == 206:
            expected = f"bytes {offset}-{size - 1}/{size}"
            if response.headers.get("Content-Range") != expected:
                raise URLError("Invalid range")
        elif response.status == 200:
            offset = 0  # Range was ignored. Do not append a second copy.
        else:
            raise URLError("Unexpected status")
        with part.open("ab" if offset else "wb") as target:
            for chunk in iter(lambda: response.read(BLOCK), b""):
                offset += len(chunk)
                if offset > size:
                    raise URLError("Unexpected length")
                target.write(chunk)


def fetch(row, part):
    for attempt in range(ATTEMPTS):
        try:
            transfer(row, part)
            if valid(part, row):
                return
            if part.exists() and part.stat().st_size >= row["size"]:
                part.unlink()  # Discard only the invalid downloader scratch file.
                reason = "checksum mismatch"
            else:
                reason = "incomplete download"
        except HTTPError as exc:
            exc.close()
            reason = "HTTP " + str(exc.code)
            if exc.code in (401, 404):
                break
        except (URLError, http.client.HTTPException, TimeoutError, ConnectionError) as exc:
            reason = type(exc).__name__  # No signed or proxy URLs in logs.
        if attempt + 1 < ATTEMPTS:
            print("RETRY", row["name"], reason, flush=True)
            time.sleep(2 ** attempt)
    raise RuntimeError(f"{row['name']} failed ({reason}). Rerun to resume.")


def install(row, path, source, packs=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    part = local(path.relative_to(ROOT).as_posix() + "." + row["sha256"][:12] + ".part")
    if part.exists() and (not part.is_file() or part.stat().st_nlink != 1):
        raise ValueError("Unsafe scratch file " + part.name)
    if source:
        shutil.copyfile(source, part)
        if not valid(part, row):
            raise RuntimeError("Copy verification failed for " + row["name"])
    elif packs is not None and row["name"] in packs.files:
        packs.assemble(row, part)
    else:
        fetch(row, part)
    # Both primitives fail if a new file appeared at the destination during transfer.
    if os.name == "nt":
        os.rename(part, path)
    else:
        os.link(part, path)
        part.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=["r03", "r02", "v14", "full"], default="r03")
    parser.add_argument("--codes", nargs="+", help="Building IDs, e.g. 015 016")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Verify existing files offline")
    mode.add_argument("--plan", action="store_true", help="Show file list and sizes offline")
    args = parser.parse_args()
    assets = manifest()
    work = select(assets, args.profile, args.codes)
    packs = Packs(assets)
    missing = []
    conflict = False
    for row, path, source in work:
        rel = path.relative_to(ROOT).as_posix()
        if args.plan:
            print("COPY" if source else "ASSET", f"{row['size'] / BLOCK:.2f} MiB", rel)
        elif not path.exists():
            missing.append((row, path, source))
            if args.check:
                print("MISSING", rel)
        elif valid(path, row):
            print("OK", rel)
        else:
            conflict = True
            print("CONFLICT", rel, file=sys.stderr)
    if args.plan:
        required = {i for row, _, src in work if not src
                    for i, _, _ in packs.files.get(row["name"], [])}
        cache = sum(packs.packs[i]["size"] for i in required)
        print(f"{len(work)} files, {sum(r['size'] for r, _, _ in work) / BLOCK:.2f} MiB on disk"
              f" + up to {cache / BLOCK:.2f} MiB in .cache/ ({len(required)} packs)")
        return 0
    if conflict:
        raise RuntimeError("Existing files differ. No files replaced. Back up your work first.")
    if args.check and missing:
        return 1
    for row, path, source in missing:
        print("COPY" if source else "GET", path.relative_to(ROOT).as_posix(), flush=True)
        install(row, path, source, packs)
    print("PASS", args.profile, len(work), "files verified")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError, KeyError, RuntimeError) as err:
        print("ERROR", str(err), file=sys.stderr)
        sys.exit(1)

