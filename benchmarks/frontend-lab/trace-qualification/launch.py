"""Stage the frozen qualification roster and use the audited client launcher."""
import argparse
from pathlib import Path
import shutil
import tempfile

import qualification as q

HERE = Path(__file__).resolve().parent
LAUNCHER = q.ROOT / "benchmarks/native-cli-trial/preflight.py"


def frozen_inputs(binary, fixture):
    path = HERE / "freeze.json"
    frozen = q.read(path)
    q.require(frozen == q.freeze(fixture, binary), "freeze or its authenticated inputs changed")
    native = q.load("published_launcher", LAUNCHER)
    revision = native.git("rev-parse", "HEAD").decode().strip()
    for artifact in (path, HERE / "launch.py"):
        relative = artifact.relative_to(q.ROOT)
        q.require(artifact.read_bytes() == native.git("show", f"HEAD:{relative}"),
                  "freeze and launcher must be committed before live dispatch")
    return frozen, native, revision


def prepare(private, fixture, binary, catalog, frozen, native, revision):
    q.require(private.parent == Path("/private/tmp") and not private.exists(), "need fresh private directory")
    sources = {variant: native.validate_source(fixture / variant) for variant in ("original", "edited")}
    prior = q.load("qualification_client", HERE.parent / "grounded-trace-pairs/study.py")
    client = Path(shutil.which("codex")).resolve()
    q.require(q.sha(client) == frozen["client_executable_sha256"], "client hash differs")
    q.require(q.sha(catalog) == frozen["model_catalog_sha256"], "catalogue hash differs")
    private.mkdir(mode=0o700)
    roster = frozen["roster"]
    stages = [
        Path(tempfile.mkdtemp(prefix="astro-cli-slot-", dir="/private/var/tmp")).resolve()
        for _ in roster
    ]
    plans = []
    for row, stage in zip(roster, stages, strict=True):
        slot = row["slot"]
        variant, treatment = row["variant"], row["arm"]
        arm = "mcp" if treatment == "directed" else "shell"
        directory = private / f"slot-{slot}"
        directory.mkdir(mode=0o700)
        corpus = stage / "corpus"
        shutil.copytree(sources[variant], corpus, ignore=shutil.ignore_patterns(".git"))
        source_pin = q.verify_source(corpus, variant, frozen)
        cache = directory / "cache"
        cache.mkdir(mode=0o700)
        client_arm = "directed" if arm == "mcp" else "native"
        preserved = frozen["settings"]["command_templates"][treatment]
        template = prior.command("birthday-original", client_arm, "/CORPUS", "/BINARY", "/CACHE", "/ANSWER")
        template[-1] = frozen["question"] + frozen["answer_format"]
        if arm == "mcp":
            template[-1] += frozen["directed_suffix"]
        q.require(template == preserved, "launcher diverges from frozen client treatment")
        argv = prior.command("birthday-original", client_arm, corpus, binary, cache, directory / "answer")
        argv[0], argv[-1] = str(client), preserved[-1]
        native.scope(argv, corpus, stages, stage, arm)
        plan = dict(slot=slot, task="birthday-" + variant, arm=arm, variant=variant,
                    frozen_arm=treatment, stage=str(stage), source_pin=source_pin, argv=argv,
                    freeze_sha256=q.sha(HERE / "freeze.json"), binary=str(binary), binary_sha256=q.sha(binary))
        native.write(directory / "plan.json", plan)
        plans.append(plan)
    native.write(private / "preparation.json", dict(plans=plans, client=str(client),
        client_sha256=q.sha(client), binary=str(binary), binary_sha256=q.sha(binary),
        catalog_sha256=q.sha(catalog), revision=revision, launcher_sha256=q.sha(LAUNCHER)))


def dispatch(private, catalog, frozen, native):
    plan_rows = native.read(private / "preparation.json")["plans"]
    q.require([(p["slot"], p["variant"], p["frozen_arm"]) for p in plan_rows] ==
              [(p["slot"], p["variant"], p["arm"]) for p in frozen["roster"]], "roster differs")
    for plan in plan_rows:
        q.verify_source(Path(plan["stage"]) / "corpus", plan["variant"], frozen)
    # The published launcher owns process deadlines, private auth handling,
    # binary checks and one-shot receipts. Only its freeze directory changes.
    native.TRIAL = HERE
    native.dispatch(private, catalog)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "dispatch"))
    for name in ("private", "fixture", "binary", "catalog"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    private, fixture, binary, catalog = (
        getattr(args, name).resolve() for name in ("private", "fixture", "binary", "catalog"))
    frozen, native, revision = frozen_inputs(binary, fixture)
    if args.action == "prepare":
        prepare(private, fixture, binary, catalog, frozen, native, revision)
    else:
        dispatch(private, catalog, frozen, native)


if __name__ == "__main__":
    main()
