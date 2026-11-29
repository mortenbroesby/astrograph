"""Compare retained installed Aider files with the frozen upstream Git tree."""
import argparse
import hashlib
import io
from pathlib import Path
import subprocess
import tarfile
import zipfile

REVISION = "a4be6ccd87ebaa59b361f3f028d116ce1761b626"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("site_packages", type=Path)
    parser.add_argument("wheel", type=Path)
    args = parser.parse_args()
    wheel_bytes = args.wheel.read_bytes()
    if hashlib.sha256(wheel_bytes).hexdigest() != "386be777c7197494a020337f18c15660fe32a5b4a350123e583bd07ad25365d8":
        raise ValueError("wheel differs from published 0.86.0 artifact")
    archive = subprocess.check_output(["git", "-C", str(args.upstream), "archive", REVISION, "aider"])
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        upstream = {m.name: tar.extractfile(m).read() for m in tar if m.isfile()}
    root = args.site_packages / "aider"
    installed = {p.relative_to(args.site_packages).as_posix(): p.read_bytes()
                 for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    with zipfile.ZipFile(io.BytesIO(wheel_bytes)) as wheel:
        published = {name: wheel.read(name) for name in wheel.namelist()
                     if name.startswith("aider/") and not name.endswith("/")}
    if installed != published:
        raise ValueError("installed package inventory or bytes differ from published wheel")
    generated = installed.pop("aider/_version.py")
    if not installed or any(upstream.get(path) != data for path, data in installed.items()):
        raise ValueError("installed source differs from upstream")
    manifest = b"".join(path.encode() + b"\0" + hashlib.sha256(data).hexdigest().encode() + b"\n"
                        for path, data in sorted(installed.items()))
    print(f"matched {len(installed)} installed files; manifest sha256 {hashlib.sha256(manifest).hexdigest()}")
    print(f"generated aider/_version.py sha256 {hashlib.sha256(generated).hexdigest()}")


if __name__ == "__main__":
    main()
