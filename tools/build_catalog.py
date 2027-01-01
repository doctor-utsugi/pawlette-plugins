#!/usr/bin/env python3
"""Writes catalog.json from plugins/ and signs it.

    python tools/build_catalog.py --repo OWNER/pawlette-plugins --key ~/.config/pawlette/plugins-signing.key

Files over MAX_IN_GIT bytes, and every .onnx, are expected as assets of the release
"<id>-v<version>"; the rest are read from the main branch. Put a model next to its
plugin.json (git ignores it) so its size and hash can be read.
"""
import argparse
import hashlib
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAX_IN_GIT = 1_000_000


def entry(folder, repo):
    manifest = json.loads((folder / "plugin.json").read_text())
    files = []
    for name in manifest["files"]:
        data = (folder / name).read_bytes()
        if name.endswith(".onnx") or len(data) > MAX_IN_GIT:
            url = f"https://github.com/{repo}/releases/download/{manifest['id']}-v{manifest['version']}/{name}"
        else:
            url = f"https://raw.githubusercontent.com/{repo}/main/plugins/{manifest['id']}/{name}"
        files.append({"name": name, "url": url, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    keys = ("id", "version", "name", "summary", "licence", "engine")
    extra = {k: manifest[k] for k in ("icon", "how", "online") if k in manifest}
    slots = sorted({s for a in manifest.get("actions", []) for s in a.get("slots", [])})
    if slots:
        extra["slots"] = slots
    # Shown before installing, so fetched like the icon, but not part of the plugin itself.
    if "preview" in manifest:
        extra["preview"] = [small(folder / name, f"https://raw.githubusercontent.com/{repo}/main/plugins/{manifest['id']}/{name}")
                            for name in manifest["preview"]]
    return {**{k: manifest[k] for k in keys}, **extra, "files": files}


def small(path, url):
    data = path.read_bytes()
    return {"name": path.name, "url": url, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--repo", required=True)
    args.add_argument("--key", required=True)
    a = args.parse_args()
    folders = sorted(p.parent for p in (ROOT / "plugins").glob("*/plugin.json"))
    catalog = ROOT / "catalog.json"
    catalog.write_text(json.dumps({"plugins": [entry(f, a.repo) for f in folders]}, indent=2) + "\n")
    key = pathlib.Path(a.key).expanduser()
    subprocess.run(["openssl", "dgst", "-sha256", "-sign", str(key), "-out", str(ROOT / "catalog.sig"), str(catalog)], check=True)
    print(f"{len(folders)} plugin(s) in {catalog.name}, signed")


if __name__ == "__main__":
    main()
