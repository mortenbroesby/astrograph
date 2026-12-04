"""Local and CI acceptance checks. Run from a clean, revision-pinned checkout."""
import argparse
import io
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def run_suite(suite):
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    passed = bool(result.testsRun and result.wasSuccessful() and
                  not result.skipped and not result.expectedFailures)
    return {"passed": passed, "status": "passed" if passed else "failed",
            "count": result.testsRun, "skipped": len(result.skipped), "details": stream.getvalue()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--revision", required=True)
    parser.add_argument("--product", action="store_true")
    args = parser.parse_args()
    revision = git("rev-parse", "HEAD")
    if args.revision != revision or git("status", "--porcelain"):
        parser.error("clean checkout at the full requested SHA required")
    sys.dont_write_bytecode = True
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    sys.path.insert(0, str(Path.cwd()))
    sys.path.insert(0, str(Path("engineering").resolve()))
    suites = {"gate": unittest.defaultTestLoader.discover("engineering/checks")}
    runner_tests = list(Path("engineering").glob("runner*test*.py"))
    if len(runner_tests) != 1:
        parser.error("runner test module missing or ambiguous")
    suites["runner"] = unittest.TestLoader().discover("engineering", pattern=runner_tests[0].name)
    if args.product or git("ls-files", "benchmarks", "tests"):
        suites["product"] = unittest.TestLoader().discover("tests")
    report = {name: run_suite(suite) for name, suite in suites.items()}
    print(json.dumps({"revision": revision, "checks": report}, indent=2))
    if not all(result["passed"] for result in report.values()):
        return 1
    if "product" in report:
        replay = Path("benchmarks/runs/targeted-read.json")
        generated = subprocess.check_output([sys.executable, "benchmarks/targeted_read.py"])
        if replay.read_bytes() != generated:
            sys.exit("failed: targeted replay differs from the pinned result")
        subprocess.run([sys.executable, "benchmarks/replay.py", str(replay)], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
