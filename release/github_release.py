"""Attach the verified npm tarballs and their native executables to the release tag."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

from release.npm_publish import ROOT, VERSION, read_bundle, require

TAG = "v" + VERSION


def make_assets(directory, output):
    package = read_bundle(directory)
    with tarfile.open(package, "r:gz") as archive:
        binary = archive.extractfile("package/bin/astrograph").read()
        notice = archive.getmember("package/LICENSE")
        require(notice.isfile() and notice.size > 0, "Expected a non-empty package/LICENSE")
        license_bytes = archive.extractfile(notice).read()
    npm_asset = output / f"astrograph-{VERSION}.tgz"
    standalone = output / f"astrograph-{VERSION}-macos-universal.tar.gz"
    shutil.copyfile(package, npm_asset)
    with standalone.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode="w") as archive:
            for name, mode, data in (("astrograph", 0o755, binary), ("LICENSE", 0o644, license_bytes)):
                entry = tarfile.TarInfo(name)
                entry.size = len(data)
                entry.mode = mode
                archive.addfile(entry, io.BytesIO(data))
    sums = []
    for path in sorted((npm_asset, standalone)):
        sums.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n")
    (output / "SHA256SUMS").write_text("".join(sums), encoding="utf-8")


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True)


def release_info():
    return json.loads(gh("release", "view", TAG, "--json", "tagName,isDraft,assets,url"))


def check_assets(info, output, *, allow_missing):
    expected = {p.name: p for p in output.iterdir()}
    for asset in info["assets"]:
        path = expected.pop(asset["name"], None)
        require(path is not None, f"Unexpected release asset {asset['name']}")
        digest = "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
        require(asset["digest"] == digest and asset["size"] == path.stat().st_size,
                f"Release asset differs: {path.name}")
    require(allow_missing or not expected, f"Missing release assets: {list(expected)}")
    return list(expected.values())


def publish(output):
    pages = json.loads(gh("api", "repos/{owner}/{repo}/releases", "--paginate", "--slurp"))
    exists = any(r["tag_name"] == TAG for page in pages for r in page)
    if not exists:
        notes = ROOT / "release/notes" / f"{VERSION}.md"
        require(notes.is_file() and notes.read_text(encoding="utf-8").strip(), "Missing versioned release notes")
        gh("release", "create", TAG, "--verify-tag", "--draft", "--title", f"Astrograph {VERSION}",
           "--notes-file", str(notes))
    info = release_info()
    require(info["tagName"] == TAG, "Wrong GitHub release tag")
    missing = check_assets(info, output, allow_missing=info["isDraft"])
    if missing:
        gh("release", "upload", TAG, *map(str, missing))
    check_assets(release_info(), output, allow_missing=False)
    if info["isDraft"]:
        gh("release", "edit", TAG, "--draft=false")
    final = release_info()
    check_assets(final, output, allow_missing=False)
    require(not final["isDraft"], "GitHub release is still a draft")
    print(final["url"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp)
        make_assets(args.directory, output)
        if args.publish:
            publish(output)
