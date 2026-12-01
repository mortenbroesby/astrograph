"""Reproduce the two prospective held-out checkouts without model sessions."""
import argparse
import io
import json
from pathlib import Path
import sys
import shutil
import subprocess
from zipfile import ZipFile

# Reuse the launcher and trace readers from the preceding qualification.
sys.path.append(str(Path(__file__).resolve().parents[1] / "trace-connecting-source"))

import trial

REVISION = "1f7ac856af8054cdc1fedd9a9d54637fb2415771"
TREE = "48cf57078af22a87803f92059ccc4e4478211380"
RETARGETS = {
    "signal-garden": (
        "demos/signal-garden", "engine.ts", "ripple-engine.ts",
        (
            (b"node.vx = (node.x / distance) * 16;", b"node.vx = (node.x / distance) * 9;"),
            (b"node.vy = (node.y / distance) * 16;", b"node.vy = (node.y / distance) * 9;"),
        ),
    ),
    "pond": (
        "demos/ecosystem-simulation", "world.ts", "reset-world.ts",
        ((b"food: Array.from({ length: 32 }", b"food: Array.from({ length: 24 }"),),
    ),
}


def replace_once(raw, old, new):
    if raw.count(old) != 1:
        raise ValueError(f"Expected one retarget site {old!r}")
    return raw.replace(old, new)


def create(repository, root):
    root.mkdir(mode=0o700)
    history = ["git", "-C", str(repository)]
    tree = subprocess.check_output([*history, "rev-parse", REVISION + "^{tree}"]).decode().strip()
    if tree != TREE:
        raise ValueError("Frontend Lab tree differs from the frozen source")
    archive = subprocess.check_output([*history, "archive", "--format=zip", REVISION])
    observations = {}
    for case, (folder, previous, current, edits) in RETARGETS.items():
        original, edited = root / case / "original", root / case / "edited"
        original.mkdir(parents=True, mode=0o700)
        with ZipFile(io.BytesIO(archive)) as files:
            files.extractall(original)
        shutil.copytree(original, edited)
        active = (original / folder / previous).read_bytes()
        for old, new in edits:
            active = replace_once(active, old, new)
        (edited / folder / current).write_bytes(active)
        index = edited / folder / "index.tsx"
        index.write_bytes(replace_once(index.read_bytes(),
            f"from './{Path(previous).stem}';".encode(),
            f"from './{Path(current).stem}';".encode()))
        observations[case] = {
            "source_pins":{variant:trial.source_pin(root / case / variant)
                           for variant in ("original", "edited")},
            "different":[f"{folder}/index.tsx", f"{folder}/{current}"],
            "original_preserved":f"{folder}/{previous}",
        }
    return observations


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(create(args.repository.resolve(strict=True), args.output.resolve()), indent=2))
