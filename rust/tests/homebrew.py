"""Exercise a local tap on a fresh Apple Silicon host with Homebrew installed."""
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from uuid import uuid4

import native_stdio


def main(formula):
    if sys.platform != "darwin" or platform.machine() != "arm64":
        raise RuntimeError("the clean install trial requires native Apple Silicon")
    brew = shutil.which("brew")
    if not brew:
        raise RuntimeError("Homebrew is required")
    env = dict(os.environ, HOMEBREW_NO_AUTO_UPDATE="1", HOMEBREW_NO_ANALYTICS="1",
               HOMEBREW_NO_INSTALL_CLEANUP="1", HOMEBREW_NO_AUTOREMOVE="1")

    def run(*args):
        subprocess.run([brew, *args], check=True, env=env)

    def output(*args):
        return subprocess.check_output([brew, *args], text=True, env=env).strip()

    # All taps share the same Cellar. Check the short name before installing.
    cellar = Path(output("--cellar"))
    if (cellar / "astrograph").exists():
        raise RuntimeError("Astrograph already exists in this Homebrew Cellar")
    print(platform.platform(), output("--version"), flush=True)
    print(formula.read_text(), flush=True)
    tap = f"astrograph/acceptance-{uuid4().hex}"
    name = f"{tap}/astrograph"
    run("tap-new", "--no-git", tap)
    try:
        dest = Path(output("--repository", tap)) / "Formula" / "astrograph.rb"
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(formula, dest)
        run("install", "--build-from-source", name)
        binary = Path(output("--prefix", name)) / "bin" / "astrograph"
        initial = output("list", "--versions", name)
        assert initial == "astrograph 0.1.0", initial
        run("test", name)
        native_stdio.main(binary)
        run("reinstall", "--build-from-source", name)
        after_reinstall = output("list", "--versions", name)
        assert after_reinstall == initial, (initial, after_reinstall)
        assert binary.resolve(strict=True).parent.parent.name == "0.1.0"
        native_stdio.main(binary)
        print(f"Homebrew reinstall unchanged: {initial} -> {after_reinstall}", flush=True)
        # Exercise an upgrade without pretending a second upstream release exists.
        text = dest.read_text()
        line = '  version "0.1.0"\n'
        assert text.count(line) == 1
        dest.write_text(text.replace(line, line + "  revision 1\n"))
        run("upgrade", "--build-from-source", name)
        installed = output("list", "--versions", name)
        assert installed.split()[0] == "astrograph" and "0.1.0_1" in installed.split()[1:], installed
        assert binary.resolve(strict=True).parent.parent.name == "0.1.0_1"
        native_stdio.main(binary)
        print(f"Homebrew upgrade: {initial} -> {installed}", flush=True)
        # Restore the known recipe before removing the currently working keg.
        shutil.copyfile(formula, dest)
        assert dest.read_bytes() == formula.read_bytes()
        run("uninstall", "--force", name)
        assert not (cellar / "astrograph").exists()
        run("install", "--build-from-source", name)
        restored = output("list", "--versions", name)
        assert restored == initial, (initial, restored)
        assert binary.resolve(strict=True).parent.parent.name == "0.1.0"
        run("test", name)
        native_stdio.main(binary)
        print(f"Homebrew rollback: {installed} -> {restored}", flush=True)
    finally:
        try:
            if (cellar / "astrograph").is_dir():
                run("uninstall", "--force", name)
        finally:
            run("untap", tap)
    assert not (cellar / "astrograph").exists()
    assert not (Path(output("--prefix")) / "bin" / "astrograph").exists()


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(strict=True))
