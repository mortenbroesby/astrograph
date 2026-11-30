"""Exercise a staged native Astrograph tarball using a disposable npm registry."""
import argparse
import base64
from functools import partial
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "packaging/npm"))
from stage import validate_archive
from release.npm_publish import PREVIOUS_LATEST, VERSION

FIXTURE_VERSION = PREVIOUS_LATEST
PROBES = ("native_stdio.py", "native_cli.py")


def fixture_archive(root):
    source = root / "fixture"
    source.mkdir()
    manifest = {"name": "astrograph", "version": FIXTURE_VERSION, "bin": {"astrograph": "command"}}
    (source / "package.json").write_text(json.dumps(manifest))
    command = source / "command"
    command.write_text(f"#!/bin/sh\necho 'astrograph {FIXTURE_VERSION}'\n")
    command.chmod(0o755)
    filename = subprocess.check_output(
        ["npm", "pack", "--offline", "--ignore-scripts", "--silent", "--cache", root / "pack-cache"],
        cwd=source, text=True,
    ).strip()
    return source / filename


def serve_versions(directory, url, archives):
    versions = {}
    for path in archives:
        with tarfile.open(path, "r:gz") as archive:
            manifest = json.load(archive.extractfile("package/package.json"))
        version = manifest["version"]
        filename = f"astrograph-{version}.tgz"
        shutil.copyfile(path, directory / filename)
        digest = hashlib.sha512(path.read_bytes()).digest()
        versions[version] = dict(manifest, dist={
            "tarball": f"{url}/{filename}",
            "integrity": "sha512-" + base64.b64encode(digest).decode(),
        })
    (directory / "astrograph").write_text(json.dumps({
        "name": "astrograph", "dist-tags": {"latest": VERSION}, "versions": versions,
    }))


def check_version(command, version):
    result = subprocess.run([command, "--version"], capture_output=True, check=True)
    assert result.stdout == f"astrograph {version}\n".encode(), result.stdout
    assert not result.stderr, result.stderr


def install(root, url, label, version, *, check=True):
    return subprocess.run([
        "npm", "install", "--global", "--ignore-scripts", "--no-audit", "--no-fund",
        "--no-update-notifier", "--registry", url, "--cache", root / f"{label}-cache",
        "--prefix", root / label, f"astrograph@{version}",
    ], cwd=root, check=check, capture_output=not check, text=True)


def exercise(root, url, archive_path):
    install(root, url, "clean", VERSION)
    command = root / "clean/bin/astrograph"
    with tarfile.open(archive_path, "r:gz") as archive:
        assert command.read_bytes() == archive.extractfile("package/bin/astrograph").read()
    subprocess.run(["lipo", command, "-verify_arch", "x86_64", "arm64"], check=True)
    check_version(command, VERSION)
    invalid = subprocess.run([command, "--version", "extra"], capture_output=True)
    assert invalid.returncode == 2 and not invalid.stdout, invalid
    assert invalid.stderr == b"Usage: astrograph --version | astrograph serve --root ABS\n", invalid
    for probe in PROBES:
        subprocess.run([sys.executable, "-B", Path(__file__).with_name(probe), command], check=True)

    for version in (FIXTURE_VERSION, VERSION, FIXTURE_VERSION):
        install(root, url, "transitions", version)
        check_version(root / "transitions/bin/astrograph", version)


def check_unsupported(root, url):
    rejected = install(root, url, "unsupported", VERSION, check=False)
    assert rejected.returncode and "EBADPLATFORM" in rejected.stderr, rejected
    assert "linux" in rejected.stderr, rejected.stderr
    assert not (root / "unsupported/bin/astrograph").exists()


def main(archive_path, cpu):
    validate_archive(archive_path, VERSION)
    expected = "x64" if cpu == "x86_64" else cpu
    host = subprocess.check_output(["node", "-p", "process.platform + '-' + process.arch"], text=True).strip()
    if expected == "linux":
        assert host.startswith("linux-"), f"Expected Linux, got {host}"
    else:
        assert host == f"darwin-{expected}", f"Expected darwin-{expected}, got {host}"
        machine = subprocess.check_output(["uname", "-m"], text=True).strip()
        assert machine == {"arm64": "arm64", "x64": "x86_64"}[expected], machine
        translated = subprocess.check_output(["sysctl", "-in", "sysctl.proc_translated"], text=True).strip()
        assert translated in ("", "0"), f"Rosetta translation active on {host}"
    with tempfile.TemporaryDirectory(prefix="astrograph npm install ") as temporary:
        root = Path(temporary)
        registry = root / "registry"
        registry.mkdir()
        handler = partial(SimpleHTTPRequestHandler, directory=registry)
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            url = f"http://127.0.0.1:{server.server_port}"
            archives = (archive_path,) if expected == "linux" else (fixture_archive(root), archive_path)
            serve_versions(registry, url, archives)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                if expected == "linux":
                    check_unsupported(root, url)
                else:
                    exercise(root, url, archive_path)
            finally:
                server.shutdown()
    print(f"Passed npm platform trial on {host}: {hashlib.sha512(archive_path.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("host", choices=("arm64", "x64", "x86_64", "linux"))
    args = parser.parse_args()
    main(args.archive.resolve(strict=True), args.host)
