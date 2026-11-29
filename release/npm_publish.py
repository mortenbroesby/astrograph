"""Publish the reviewed Astrograph 2.0.0 tarball and verify registry bytes."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import time
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

VERSION = "2.0.0"
REGISTRY = "https://registry.npmjs.org/"
RUNNERS = {"darwin-arm64": "macos-15", "darwin-x64": "macos-15-intel"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_bundle(root):
    copies = []
    for target in RUNNERS:
        files = list((root / ("native-npm-" + target)).rglob("*.tgz"))
        require(len(files) == 1, f"Expected the single tested astrograph tarball for {target}")
        copies.append(files[0])
    require(copies[0].read_bytes() == copies[1].read_bytes(), "Mac hosts tested different tarballs")
    with tarfile.open(copies[0], "r:gz") as archive:
        manifest = json.load(archive.extractfile("package/package.json"))
        require((manifest["name"], manifest["version"]) == ("astrograph", VERSION), "Unexpected release package")
        require(not manifest.get("optionalDependencies") and not manifest.get("dependencies"),
                "The native package must be self-contained")
        require(manifest.get("publishConfig", {}) in ({}, {"access": "public"}), "Unexpected publish override")
        require(manifest.get("bin") == {"astrograph": "bin/astrograph"}, "Expose the universal executable directly")
        require(set(manifest.get("os", [])) == {"darwin"} and set(manifest.get("cpu", [])) == {"x64", "arm64"},
                "Advertise both supported Mac architectures")
        member = archive.getmember("package/bin/astrograph")
        require(member.isfile() and member.mode & 0o111, "Missing executable bit on bin/astrograph")
    return copies[0]


def metadata(name):
    try:
        with urlopen(REGISTRY + name, timeout=30) as response:
            return json.load(response)
    except HTTPError as error:
        if error.code == 404:
            return {}
        raise


def registry_digest(name):
    version = metadata(name).get("versions", {}).get(VERSION)
    if version is None:
        return None
    dist = version["dist"]
    require(dist["tarball"].startswith(REGISTRY), f"Unexpected registry tarball URL for {name}")
    with urlopen(dist["tarball"], timeout=60) as response:
        digest = hashlib.file_digest(response, "sha512").digest()
    require(dist["integrity"] == "sha512-" + base64.b64encode(digest).decode(), f"Registry integrity mismatch: {name}")
    return digest


def verify_binding():
    # Use the same package-specific, short-lived exchange as npm's OIDC publisher.
    endpoint = os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"]
    separator = "&" if urlsplit(endpoint).query else "?"
    request = Request(endpoint + separator + urlencode({"audience": "npm:registry.npmjs.org"}),
                      headers={"Authorization": "Bearer " + os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]})
    with urlopen(request, timeout=30) as response:
        identity = json.load(response)["value"]
    exchange = Request(REGISTRY + "-/npm/v1/oidc/token/exchange/package/astrograph", method="POST",
                       headers={"Authorization": "Bearer " + identity})
    with urlopen(exchange, timeout=30) as response:
        require(json.load(response).get("token"), "npm rejected the astrograph publisher")
    print("npm accepted the ci.yml identity for astrograph")


def publish_verified(path):
    expected = hashlib.sha512(path.read_bytes()).digest()
    existing = registry_digest("astrograph")
    require(existing is None or existing == expected, "Already-published astrograph bytes differ")
    if existing is None:
        npm_publish("astrograph", path)
        require(registry_digest("astrograph") == expected, "Registry readback differs for astrograph")


def npm_publish(name, path):
    subprocess.run(["npm", "publish", str(path.resolve()), "--registry", REGISTRY, "--ignore-scripts",
                    "--access", "public", "--tag", "latest", "--provenance"], check=True)
    # npm can accept the upload several minutes before public reads return it.
    deadline = time.monotonic() + 600
    while time.monotonic() < deadline:
        if VERSION in metadata(name).get("versions", {}):
            return
        time.sleep(10)
    raise ValueError(f"npm accepted {name}@{VERSION} but it is not visible yet. "
                     "Check the registry and rerun the failed job with the same artifact.")


def smoke(spec, runner_os, runner_cpu, package):
    host = subprocess.check_output(["node", "-p", "process.platform + '-' + process.arch"], text=True).strip()
    require(host == runner_os + "-" + runner_cpu, f"Unexpected native host {host}")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["npm", "install", "--prefix", tmp, "--cache", str(Path(tmp) / "cache"),
                        "--ignore-scripts", "--no-audit", "--registry", REGISTRY, spec], check=True)
        node_modules = Path(tmp) / "node_modules"
        manifest = json.loads((node_modules / "astrograph/package.json").read_text())
        require(manifest["version"] == VERSION, "Wrong installed version of astrograph")
        exe = node_modules / ".bin/astrograph"
        with tarfile.open(package, "r:gz") as archive:
            expected = archive.extractfile("package/bin/astrograph").read()
        require(exe.read_bytes() == expected, "npm bin differs from the verified universal executable")
        subprocess.run(["lipo", str(exe), "-verify_arch", "arm64", "x86_64"], check=True)
        reported = subprocess.check_output([str(exe), "--version"], text=True).strip().split()
        require(reported and reported[-1] == VERSION, "Wrong executable version")
        subprocess.run(["python3", "rust/tests/native_stdio.py", str(exe)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["inspect", "bindings", "candidate", "publish", "latest"])
    parser.add_argument("directory", type=Path, nargs="?")
    parser.add_argument("--target", choices=RUNNERS)
    args = parser.parse_args()
    if args.step == "bindings":
        verify_binding()
        return
    if args.directory is None:
        parser.error("staged tarball directory required")
    package = read_bundle(args.directory)
    if args.step == "inspect":
        print(hashlib.sha256(package.read_bytes()).hexdigest())
        return
    if args.step in ("candidate", "latest"):
        require(args.target in RUNNERS, "Select a staged target")
        spec = str(package.resolve()) if args.step == "candidate" else "astrograph"
        smoke(spec, *args.target.split("-"), package)
        return
    latest = metadata("astrograph").get("dist-tags", {}).get("latest")
    require(latest in ("1.0.4-alpha.255", VERSION), f"Unexpected current astrograph latest: {latest}")
    publish_verified(package)
    require(metadata("astrograph")["dist-tags"].get("latest") == VERSION, "npm latest did not resolve to 2.0.0")


if __name__ == "__main__":
    main()
