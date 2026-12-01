"""Private controller launcher using the existing matched trial's client profile."""
import argparse
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
TRIAL = ROOT / "benchmarks/native-cli-trial"
PRIOR = ROOT / "benchmarks/frontend-lab/grounded-trace-pairs"
DEADLINE = 100
PRIVATE_SOURCE_ROOTS = tuple(Path(root) for root in ("/Users", "/private/tmp", "/private/var/folders"))


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(["git", "-C", ROOT, *args])


def scope(argv, corpus, stages, stage, arm):
    # The normal sandbox's deny on /private/tmp also denies ancestor metadata
    # needed by the CLI. Keep receipts there and stage source under /private/var/tmp.
    fields = {
        ":root": "read",
        **{str(root): "deny" for root in PRIVATE_SOURCE_ROOTS},
        str(corpus): "read",
        **{str(other): "deny" for other in stages if other != stage},
    }
    if arm == "cli":
        fields[str(stage / "tools")] = "read"
        fields[str(stage / "cache")] = "write"
    key = "permissions.trial.filesystem="
    index = next(i for i, member in enumerate(argv) if member.startswith(key))
    argv[index] = key + "{" + ",".join(
        json.dumps(path) + "=" + json.dumps(mode) for path, mode in fields.items()
    ) + "}"


def validate_fixture(fixture):
    fixture = fixture.resolve()
    require(any(fixture != root and fixture.is_relative_to(root) for root in PRIVATE_SOURCE_ROOTS),
            "unstaged source fixture must be beneath an explicitly denied directory")
    return fixture


def validate_source(source):
    source = validate_fixture(source)
    for directory, dirs, files in os.walk(source):
        dirs[:] = [name for name in dirs if name != ".git"]
        for name in dirs + files:
            if name != ".git":
                path = Path(directory) / name
                require(not path.is_symlink(), f"source contains symlink: {path}")
    return source


def validate_executables(preparation, plan):
    client = Path(plan["argv"][0])
    binary = Path(plan["binary"])
    require(client.is_absolute() and client == Path(preparation["client"])
            and digest(client) == preparation["client_sha256"], "prepared client hash differs")
    expected = Path(plan["stage"]) / "tools/astrograph" if plan["arm"] == "cli" else Path(preparation["binary"])
    require(binary == expected and digest(binary) == plan["binary_sha256"] == preparation["binary_sha256"],
            "prepared release hash differs")
    if plan["arm"] == "mcp":
        require("mcp_servers.astrograph.command=" + json.dumps(str(binary)) in plan["argv"],
                "MCP command differs from the verified release")


def prepare(args):
    validate_fixture(args.fixture)
    sources = {variant: validate_source(args.fixture / variant)
               for variant in ("original", "edited")}
    spec = importlib.util.spec_from_file_location("prior_study", PRIOR / "study.py")
    prior = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prior)
    freeze_path = TRIAL / "freeze.json"
    freeze = read(freeze_path)
    require(freeze_path.read_bytes() == git("show", "HEAD:benchmarks/native-cli-trial/freeze.json"),
            "freeze must be committed before live dispatch")
    require(freeze["preflight_deadline_seconds"] == DEADLINE, "deadline differs from preflight protocol")
    require(freeze["model"] == prior.MODEL and freeze["reasoning"] == "low", "client treatment differs")
    client = Path(shutil.which("codex")).resolve()
    require(digest(client) == freeze["client_executable_sha256"], "client hash differs")
    require(digest(args.catalog) == freeze["model_catalog_sha256"], "catalog hash differs")
    require(digest(args.binary) == freeze["binary_sha256"], "release hash differs")
    pins = prior.verify_sources(sources["original"], sources["edited"])
    private = args.private.resolve()
    require(private.parent == Path("/private/tmp") and not private.exists(), "need a fresh private output")
    private.mkdir(mode=0o700)
    slots = [(row["task"], row["arm"]) for row in freeze["preflight_roster"]]
    stages = [
        Path(tempfile.mkdtemp(prefix="astro-cli-slot-", dir="/private/var/tmp")).resolve()
        for _ in slots
    ]
    plans = []
    for slot, ((task, arm), stage) in enumerate(zip(slots, stages), 1):
        variant = task.rsplit("-", 1)[1]
        directory = private / f"slot-{slot}"
        directory.mkdir(mode=0o700)
        corpus = stage / "corpus"
        shutil.copytree(sources[variant], corpus, ignore=shutil.ignore_patterns(".git"))
        cache = (stage if arm == "cli" else directory) / "cache"
        cache.mkdir(mode=0o700)
        binary = args.binary
        if arm == "cli":
            (stage / "tools").mkdir()
            binary = stage / "tools/astrograph"
            shutil.copy2(args.binary, binary)
        route = {
            "shell": " Use ordinary shell source reads for evidence.",
            "cli": f" Use the released Astrograph CLI at {binary} for local source evidence. Use ordinary local source reads as needed.",
            "mcp": " Consult the registered Astrograph MCP server for local source evidence. Use ordinary local source reads as needed.",
        }[arm]
        argv = prior.command(task, "directed" if arm == "mcp" else "native",
                             corpus, binary, cache, directory / "answer")
        argv[0] = str(client)
        scope(argv, corpus, stages, stage, arm)
        if arm == "cli":
            argv[-1:-1] = ["-c", "shell_environment_policy.set.ASTROGRAPH_CACHE_DIR=" + json.dumps(str(cache))]
        argv[-1] = freeze["question"] + " " + freeze["format"] + route
        plan = dict(slot=slot, task=task, arm=arm, argv=argv, source_pin=pins[variant],
                    stage=str(stage), freeze_sha256=digest(freeze_path),
                    binary=str(binary), binary_sha256=digest(binary))
        write(directory / "plan.json", plan)
        plans.append(plan)
    write(private / "preparation.json", dict(plans=plans, client=str(client), client_sha256=digest(client),
          binary=str(args.binary), binary_sha256=digest(args.binary),
          catalog_sha256=digest(args.catalog), revision=git("rev-parse", "HEAD").decode().strip(),
          launcher_sha256=digest(Path(__file__))))
    return private


def dispatch(private, catalog):
    private = private.resolve()
    require(private.parent == Path("/private/tmp") and not private.stat().st_mode & 0o077,
            "private evidence directory required")
    preparation = read(private / "preparation.json")
    freeze_path = TRIAL / "freeze.json"
    freeze = read(freeze_path)
    for pin in ("client_executable_sha256", "binary_sha256", "model_catalog_sha256"):
        prepare_key = {"client_executable_sha256": "client_sha256", "model_catalog_sha256": "catalog_sha256"}.get(pin, pin)
        require(freeze[pin] == preparation[prepare_key], "prepared executable or catalogue pin differs")
    require(preparation["revision"] == git("rev-parse", "HEAD").decode().strip(), "revision changed")
    require(preparation["launcher_sha256"] == digest(Path(__file__)), "launcher changed")
    require(preparation["catalog_sha256"] == digest(catalog), "catalog changed")
    for plan in preparation["plans"]:
        directory = private / f"slot-{plan['slot']}"
        require(plan == read(directory / "plan.json") and plan["freeze_sha256"] == digest(freeze_path),
                "slot plan or freeze changed")
        if (directory / "terminal.json").is_file():
            continue
        require(not (directory / "launch.json").exists(), "unfinished slot needs reconciliation")
        validate_executables(preparation, plan)
        profile = directory / "client-config"
        profile.mkdir(mode=0o700)
        shutil.copyfile(catalog, profile / "models.json")
        auth = profile / "auth.json"
        auth.symlink_to(Path.home() / ".codex/auth.json")
        env = {key: value for key, value in os.environ.items()
               if key not in ("CODEX_THREAD_ID", "CODEX_SESSION_ID", "CODEX_TOOL_CALL_ID", "CODEX_CI")}
        env.update(CODEX_HOME=str(profile), CODEX_ROLLOUT_TRACE_ROOT=str(directory / "traces"))
        code, state = None, "launch-failed"
        start = time.monotonic()
        try:
            write(directory / "launch.json", dict(plan=plan, started_unix_ns=time.time_ns()))
            with (directory / "events").open("xb") as stdout, (directory / "stderr").open("xb") as stderr:
                child = subprocess.Popen(plan["argv"], cwd=Path(plan["stage"]) / "corpus",
                                         env=env, stdout=stdout, stderr=stderr, start_new_session=True)
                try:
                    code = child.wait(timeout=DEADLINE)
                    state = "completed" if code == 0 else "failed"
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    code = child.wait()
                    state = "timeout"
        finally:
            auth.unlink()
            write(directory / "terminal.json",
                  dict(state=state, exit_code=code, seconds=time.monotonic()-start))
        print(plan["slot"], plan["task"], plan["arm"], state, flush=True)


def coverage(answer, facts):
    """Coordinates alone cannot establish semantic correctness or independence."""
    claims = json.loads(answer)['claims']
    require(isinstance(claims, list) and claims, 'missing claims')
    citations = []
    for claim in claims:
        require(isinstance(claim['text'], str) and claim['text'].strip(), 'empty claim')
        require(isinstance(claim['citations'], list) and claim['citations'], 'uncited claim')
        for citation in claim['citations']:
            path, start, end = citation['path'], citation['start'], citation['end']
            require(isinstance(path, str) and not Path(path).is_absolute()
                    and '..' not in Path(path).parts, 'nonrelative citation')
            require(type(start) is int and type(end) is int and 1 <= start <= end
                    and end-start < 8, 'invalid citation range')
            citations.append(citation)
    return all(any(c['path'] == fact['path'] and c['start'] <= fact['lines'][0]
        and c['end'] >= fact['lines'][1] for c in citations) for fact in facts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "dispatch"))
    parser.add_argument("private", type=Path)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--fixture", type=Path)
    parser.add_argument("--binary", type=Path)
    args = parser.parse_args()
    args.catalog = args.catalog.resolve()
    if args.action == "prepare":
        args.fixture, args.binary = args.fixture.resolve(), args.binary.resolve()
        prepare(args)
    else:
        dispatch(args.private, args.catalog)


if __name__ == "__main__":
    os.umask(0o077)
    main()
