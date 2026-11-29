"""Attach the verified npm tarballs and their native executables to the release tag."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tarfile
import tempfile

from release.npm_publish import VERSION, read_bundle, require

TAG = "v" + VERSION
CPU = {"darwin-arm64": 0x0100000C, "darwin-x64": 0x01000007}


def binary_bytes(tarball, target):
    with tarfile.open(tarball, "r:gz") as archive:
        files = [m for m in archive.getmembers() if m.isfile() and Path(m.name).name == "astrograph"]
        require(len(files) == 1, f"Expected one astrograph executable in {tarball}")
        binary = archive.extractfile(files[0]).read()
    header = struct.pack("<II", 0xFEEDFACF, CPU[target])
    require(binary.startswith(header), f"Executable does not match {target}")
    return binary


def make_assets(directory, output):
    packages, targets = read_bundle(directory)
    for name, tarball in packages.items():
        shutil.copyfile(tarball, output / f"{name}-{VERSION}.tgz")
    for target in targets:
        binary = binary_bytes(packages["astrograph-" + target], target)
        path = output / f"astrograph-{VERSION}-{target}.tar.gz"
        with path.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w") as archive:
                entry = tarfile.TarInfo("astrograph")
                entry.size = len(binary)
                entry.mode = 0o755
                archive.addfile(entry, io.BytesIO(binary))
    sums = []
    for path in sorted(output.iterdir()):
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
        gh("release", "create", TAG, "--verify-tag", "--draft", "--title", f"Astrograph {VERSION}",
           "--notes", f"Install the native CLI with npm install -g astrograph@{VERSION}, or download the archive for your Mac. Verify downloaded assets with SHA256SUMS.")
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
