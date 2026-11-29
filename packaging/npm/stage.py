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


def check_universal(binary):
    if len(binary) < 48 or struct.unpack_from(">II", binary) != (0xcafebabe, 2):
        raise ValueError("Expected a universal Mach-O with two slices")
    regions = []
    cpus = set()
    for offset in (8, 28):
        cpu, subtype, start, size, alignment = struct.unpack_from(">IIIII", binary, offset)
        end = start + size
        if (cpu not in CPUS.values() or cpu in cpus or alignment > 31 or start < 48
                or start % (1 << alignment) or size < 32 or end > len(binary)):
            raise ValueError("Invalid Mach-O slice table")
        cpus.add(cpu)
        regions.append((start, end))
        magic, thin_cpu, thin_subtype, kind, count, length = struct.unpack_from("<6I", binary, start)
        if (magic, thin_cpu, thin_subtype, kind) != (0xfeedfacf, cpu, subtype, 2):
            raise ValueError("Invalid executable slice header")
        cursor = start + 32
        limit = cursor + length
        if limit > end or not 0 < count <= length // 8:
            raise ValueError("Invalid Mach-O load commands")
        for _ in range(count):
            if cursor + 8 > limit:
                raise ValueError("Truncated Mach-O command")
            _, command_size = struct.unpack_from("<II", binary, cursor)
            if command_size < 8 or command_size % 8 or cursor + command_size > limit:
                raise ValueError("Invalid Mach-O command size")
            cursor += command_size
        if cursor != limit:
            raise ValueError("Inconsistent Mach-O command count")
    first, second = sorted(regions)
    if first[1] > second[0]:
        raise ValueError("Overlapping Mach-O slices")


def validate_archive(archive, version):
    stable_version(version)
    with tarfile.open(archive, "r:gz") as bundle:
        members = bundle.getmembers()
        names = [member.name for member in members]
        if len(names) != len(set(names)):
            raise ValueError("Duplicate archive entries")
        allowed = {"package/package.json", "package/bin/astrograph"}
        metadata = re.compile(r"package/(?:readme|licen[sc]e|copying|notice|changelog)(?:[-_][a-z0-9]+)*(?:\.(?:md|txt|rst|mdown|markdown))?", re.I)
        for member in members:
            name = member.name
            if not member.isfile() or (name not in allowed and not metadata.fullmatch(name)):
                raise ValueError(f"Unexpected archive entry: {name}")
            if bool(member.mode & 0o111) != (name == "package/bin/astrograph"):
                raise ValueError(f"Unexpected archive mode: {name}")
        if not allowed.issubset(names):
            raise ValueError("Missing package manifest or executable")
        manifest = json.load(bundle.extractfile("package/package.json"))
        for key in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies", "bundledDependencies", "bundleDependencies"):
            if key in manifest:
                raise ValueError(f"Package must not declare {key}")
        if (manifest.get("name") != "astrograph" or manifest.get("version") != version
                or manifest.get("bin") != {"astrograph": "bin/astrograph"}
                or manifest.get("os") != ["darwin"]
                or sorted(manifest.get("cpu", [])) != ["arm64", "x64"]):
            raise ValueError("Invalid package manifest")
        executable = bundle.extractfile("package/bin/astrograph").read()
        check_universal(executable)
        return executable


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
        if validate_archive(archive, version) != binary.read_bytes():
            raise ValueError("npm changed the universal executable")
        shutil.move(archive, destination / archive.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("arm64", "x86_64", "destination"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    pack(args.arm64, args.x86_64, args.destination)
