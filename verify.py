"""离线校验公开仓库的基线资料和已下载的 Blender 文件。"""
import argparse
import hashlib
import json
import re
import sys

from fetch_assets import ROOT as BASE, local as at, manifest, select, valid


# prepare.py imports BASE, at, sha and check. Use the downloader's path rules.
def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check(entry):
    return valid(at(entry["path"]), entry)


def read(name):
    return json.loads(at(name).read_text(encoding="utf-8-sig"))


def index(assets):
    rows = {}
    seen = set()
    for row in read("manifest.json")["files"]:
        name = row["path"]
        if (not name.startswith(("新版本开发/", "参考/")) or name.casefold() in seen
                or type(row["size"]) is not int or row["size"] < 0
                or not re.fullmatch("[0-9a-f]{64}", row["sha256"])):
            raise ValueError(f"清单条目无效或重复 {name}")
        at(name)
        seen.add(name.casefold())
        rows[name] = row
    expected = {path.relative_to(BASE).as_posix(): row
                for row, path, _ in select(assets, "full", None)}
    if {p for p in rows if p.lower().endswith(".blend")} != set(expected):
        raise ValueError("两份清单的模型路径不一致，应含 30 个文件")
    for name, row in expected.items():
        if any(rows[name][key] != row[key] for key in ("size", "sha256")):
            raise ValueError(f"两份清单的大小或摘要不一致 {name}")
    return rows


def review(rows, assets):
    # Original readback hashes refer to the local, pre-publication models.
    # Verify public .blend bytes against the release manifest above.
    for key, model in assets.items():
        version, code = key[:3], key[4:7]
        if version not in ("R02", "R03"):
            continue
        folder, filename = model["path"].rsplit("/", 1)
        prefix = f"{folder}/过程/{code}_"
        meta = read(rows[prefix + "回读.json"]["path"])
        if meta["code"] != code or meta["file"] != filename or prefix + "镜位.json" not in rows:
            raise ValueError(f"模型与回读或镜位记录不匹配 {key}")
        for lib, digest in meta["deps"].items():
            path = f"{folder}/构件库/{lib}"
            if rows[path]["sha256"] != digest:
                raise ValueError(f"构件库摘要不匹配 {path}")
        for view in ("整栋", "近景"):
            stem = f"{view}_{version}"
            shot = read(rows[prefix + stem + ".json"]["path"])
            image = f"{folder}/校样/{code}_{stem}.png"
            if rows[image]["sha256"] != shot["image"]:
                raise ValueError(f"校样与出图记录不匹配 {image}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="要求全部 30 个 Blender 文件到位")
    args = parser.parse_args()
    assets = manifest()
    rows = index(assets)
    issues = skipped = models = 0
    for name, row in rows.items():
        blend = name.endswith(".blend")
        if blend and not args.full and not at(name).exists():
            skipped += 1
            continue
        if not check(row):
            issues += 1
            print("缺失或内容不符", name, file=sys.stderr)
        elif blend:
            models += 1
    if issues:
        print(f"校验失败，共 {issues} 个文件异常", file=sys.stderr)
        return 1
    review(rows, assets)
    print(f"校验通过，资料 {len(rows) - models - skipped} 个，模型及构件库 {models}/30，跳过 {skipped} 个")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError) as err:
        print("校验失败", err, file=sys.stderr)
        sys.exit(1)
