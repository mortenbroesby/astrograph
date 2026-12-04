"""Report engineering functions that newly exceed Ruff's C901 limit or get worse."""
import ast
import json
from pathlib import Path
import re
import subprocess
import sys


def function_names(source):
    definitions = (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    names = {}

    def visit(node, parents):
        if isinstance(node, definitions):
            parents = (*parents, node.name)
            names[node.lineno] = ".".join(parents)
        for child in ast.iter_child_nodes(node):
            visit(child, parents)

    visit(ast.parse(source.read_bytes()), ())
    return names


def scan(root):
    run = subprocess.run(
        ["ruff", "check", "--isolated", "--no-cache", "--ignore-noqa", "--select", "C901",
         "--output-format", "json", "engineering"], cwd=root, stdout=subprocess.PIPE, check=False)
    if run.returncode not in (0, 1):
        run.check_returncode()
    scores = {}
    names = {}
    for finding in json.loads(run.stdout):
        match = re.fullmatch(r"`.+` is too complex \((\d+) > \d+\)", finding["message"])
        if finding["code"] != "C901" or not match:
            raise ValueError(finding["message"])
        path = Path(finding["filename"])
        if path not in names:
            names[path] = function_names(path)
        key = (path.relative_to(root), names[path][finding["location"]["row"]])
        scores.setdefault(key, []).append(int(match[1]))
    return scores


def regressions(before, after):
    for key, scores in sorted(after.items()):
        prior = sorted(before.get(key, []), reverse=True)
        for index, score in enumerate(sorted(scores, reverse=True)):
            previous = prior[index] if index < len(prior) else 10
            if score > previous:
                yield f"{key[0]} {key[1]}: C901 {score} (previous limit {previous})"


if __name__ == "__main__":
    base, head = (scan(Path(arg).resolve()) for arg in sys.argv[1:])
    findings = list(regressions(base, head))
    print("\n".join(findings) or "No new or worsened engineering complexity findings.")
    sys.exit(bool(findings))
