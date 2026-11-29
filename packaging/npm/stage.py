"""Pack both native Astrograph builds into one macOS npm tarball."""
import argparse
import filecmp
import json
import re
import shutil
import struct
import subprocess
import tarfile
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CPUS = {"arm64": 0x0100000C, "x86_64": 0x01000007}


def stable_version(version):
    if not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", version):
        raise ValueError(f"Expected stable numeric release version, got {version!r}")
    return version


def check_native(path, arch):
    with path.open("rb") as binary:
        header = binary.read(16)
    if len(header) != 16:
        raise ValueError(f"Truncated Mach-O: {path}")
    magic, cpu, _, filetype = struct.unpack("<IIII", header)
    if (magic, cpu, filetype) != (0xfeedfacf, CPUS[arch], 2):
        raise ValueError(f"Expected a thin {arch} Mach-O executable: {path}")
    subprocess.run(["lipo", path, "-verify_arch", arch], check=True)


def pack(arm64, x86_64, destination):
    project = tomllib.loads((ROOT / "Cargo.toml").read_text())["package"]
    version = stable_version(project["version"])
    destination.mkdir(parents=True, exist_ok=True)
    if any(destination.iterdir()):
        raise ValueError("Pack destination must be empty")
    sources = {"arm64": arm64, "x86_64": x86_64}
    for arch, source in sources.items():
        check_native(source, arch)
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        package = work / "package"
        binary = package / "bin" / "astrograph"
        binary.parent.mkdir(parents=True)
        subprocess.run(["lipo", "-create", arm64, x86_64, "-output", binary], check=True)
        binary.chmod(0o755)
        subprocess.run(["lipo", binary, "-verify_arch", *sources], check=True)
        for arch, source in sources.items():
            thin = work / arch
            subprocess.run(["lipo", binary, "-thin", arch, "-output", thin], check=True)
            if not filecmp.cmp(source, thin, shallow=False):
                raise ValueError(f"Universal {arch} slice differs from reviewed input")
        manifest = {key: project[key] for key in ("name", "version", "description", "license", "repository")}
        manifest.update(bin={"astrograph": "bin/astrograph"}, os=["darwin"], cpu=["arm64", "x64"])
        (package / "package.json").write_text(json.dumps(manifest, indent=2) + "\n")
        shutil.copyfile(ROOT / "LICENSE", package / "LICENSE")
        shutil.copyfile(ROOT / "packaging/npm/README.md", package / "README.md")
        subprocess.run(["npm", "pack", "--ignore-scripts", "--pack-destination", work], cwd=package, check=True)
        archive = work / f"astrograph-{version}.tgz"
        with tarfile.open(archive) as bundle:
            expected = {"package/" + name for name in ("bin/astrograph", "README.md", "LICENSE", "package.json")}
            members = bundle.getmembers()
            if len(members) != len(expected) or set(bundle.getnames()) != expected:
                raise ValueError("Unexpected package contents")
            for member in members:
                executable = member.name == "package/bin/astrograph"
                if not member.isfile() or bool(member.mode & 0o111) != executable:
                    raise ValueError(f"Unexpected archive mode: {member.name}")
            if bundle.extractfile("package/bin/astrograph").read() != binary.read_bytes():
                raise ValueError("npm changed the universal executable")
        shutil.move(archive, destination / archive.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("arm64", "x86_64", "destination"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    pack(args.arm64, args.x86_64, args.destination)
