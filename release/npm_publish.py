"""Publish the reviewed Astrograph 2.0.0 tarballs and verify registry bytes."""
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
    packages = {}
    targets = []
    deps = {}
    for folder in sorted(root.glob("native-npm-*")):
        target = folder.name.removeprefix("native-npm-")
        require(target in RUNNERS, f"Unsupported release target {target}")
        platform = "astrograph-" + target
        found = []
        for path in sorted(folder.rglob("*.tgz")):
            with tarfile.open(path, "r:gz") as archive:
                manifest = json.load(archive.extractfile("package/package.json"))
            name = manifest["name"]
            require(manifest["version"] == VERSION, f"Wrong version in {path}")
            require(manifest.get("publishConfig", {}) in ({}, {"access": "public"}), f"Unexpected publish override in {path}")
            if name == "astrograph":
                deps = manifest["optionalDependencies"]
            else:
                os_name, cpu = target.split("-")
                require(name == platform and manifest["os"] == [os_name] and manifest["cpu"] == [cpu],
                        f"Wrong native package for {target}")
            found.append(name)
            if name in packages:
                require(path.read_bytes() == packages[name].read_bytes(), f"Conflicting tarballs for {name}")
            packages[name] = path
        require(sorted(found) == ["astrograph", platform], f"Expected wrapper and native package for {target}")
        targets.append(target)
    require({"darwin-arm64", "darwin-x64"}.issubset(targets), "Both verified Mac targets are required")
    require(deps == {"astrograph-" + t: VERSION for t in targets}, "Wrapper dependencies differ from verified targets")
    return packages, targets


def bundle_fingerprint(packages):
    digests = {name: hashlib.sha512(path.read_bytes()).hexdigest() for name, path in packages.items()}
    receipt = json.dumps(digests, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(receipt).hexdigest()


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


def verify_bindings(names):
    # Use the same package-specific, short-lived exchange as npm's OIDC publisher.
    endpoint = os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"]
    separator = "&" if urlsplit(endpoint).query else "?"
    request = Request(endpoint + separator + urlencode({"audience": "npm:registry.npmjs.org"}),
                      headers={"Authorization": "Bearer " + os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]})
    with urlopen(request, timeout=30) as response:
        identity = json.load(response)["value"]
    failures = []
    for name in names:
        exchange = Request(REGISTRY + "-/npm/v1/oidc/token/exchange/package/" + name, method="POST",
                           headers={"Authorization": "Bearer " + identity})
        try:
            with urlopen(exchange, timeout=30) as response:
                require(json.load(response).get("token"), f"No publisher binding for {name}")
        except HTTPError as error:
            failures.append(f"{name} (HTTP {error.code})")
        else:
            print(f"npm accepted the ci.yml identity for {name}")
    require(not failures, "npm rejected the ci.yml identity for: " + ", ".join(failures))


def publish_group(packages, read_digest, publish):
    pending = []
    for name, path in packages.items():
        expected = hashlib.sha512(path.read_bytes()).digest()
        existing = read_digest(name)
        require(existing is None or existing == expected, f"Already-published bytes differ for {name}")
        if existing is None:
            pending.append((name, path, expected))
    for name, path, expected in pending:
        publish(name, path)
        require(read_digest(name) == expected, f"Registry readback differs for {name}")


def npm_publish(name, path):
    subprocess.run(["npm", "publish", str(path.resolve()), "--registry", REGISTRY, "--ignore-scripts",
                    "--access", "public", "--tag", "latest", "--provenance"], check=True)
    for _ in range(12):
        if VERSION in metadata(name).get("versions", {}):
            return
        time.sleep(5)
    raise ValueError(f"Timed out waiting for {name}@{VERSION}")


def smoke(spec, runner_os, runner_cpu):
    host = subprocess.check_output(["node", "-p", "process.platform + '-' + process.arch"], text=True).strip()
    require(host == runner_os + "-" + runner_cpu, f"Unexpected native host {host}")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["npm", "install", "--prefix", tmp, "--cache", str(Path(tmp) / "cache"),
                        "--ignore-scripts", "--no-audit", "--registry", REGISTRY, spec], check=True)
        node_modules = Path(tmp) / "node_modules"
        for name in ("astrograph", "astrograph-" + host):
            manifest = json.loads((node_modules / name / "package.json").read_text())
            require(manifest["version"] == VERSION, f"Wrong installed version of {name}")
        exe = node_modules / ".bin/astrograph"
        reported = subprocess.check_output([str(exe), "--version"], text=True).strip().split()
        require(reported and reported[-1] == VERSION, "Wrong executable version")
        subprocess.run(["python3", "rust/tests/native_stdio.py", str(exe)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["inspect", "bindings", "platforms", "candidate", "wrapper", "latest"])
    parser.add_argument("directory", type=Path, nargs="?")
    parser.add_argument("--target", choices=RUNNERS)
    args = parser.parse_args()
    if args.step == "bindings":
        verify_bindings(["astrograph", *("astrograph-" + target for target in RUNNERS)])
        return
    if args.directory is None:
        parser.error("staged tarball directory required")
    packages, targets = read_bundle(args.directory)
    if args.step == "inspect":
        print(bundle_fingerprint(packages))
        return
    if args.step in ("candidate", "latest"):
        require(args.target in targets, "Select a staged target")
        spec = str(packages["astrograph"].resolve()) if args.step == "candidate" else "astrograph@latest"
        smoke(spec, *args.target.split("-"))
        return
    wrapper = packages.pop("astrograph")
    latest = metadata("astrograph").get("dist-tags", {}).get("latest")
    require(latest in ("1.0.4-alpha.255", VERSION), f"Unexpected current astrograph latest: {latest}")
    wrapper_digest = registry_digest("astrograph")
    require(wrapper_digest in (None, hashlib.sha512(wrapper.read_bytes()).digest()), "Existing wrapper differs")
    if args.step == "platforms":
        publish_group(packages, registry_digest, npm_publish)
    else:
        for name, path in packages.items():
            require(registry_digest(name) == hashlib.sha512(path.read_bytes()).digest(), f"Unverified platform {name}")
        publish_group({"astrograph": wrapper}, registry_digest, npm_publish)
        require(metadata("astrograph")["dist-tags"].get("latest") == VERSION, "Wrapper latest did not resolve to 2.0.0")


if __name__ == "__main__":
    main()
