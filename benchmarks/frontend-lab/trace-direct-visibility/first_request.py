"""Rehearse the full first-request tool and prompt checks before dispatch."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import re

# Reuse the launcher and trace readers from the preceding qualification.
sys.path.append(str(Path(__file__).resolve().parents[1] / "trace-connecting-source"))

import guidance

ASTROGRAPH = "mcp__astrograph"
FUNCTIONS = {"follow_import", "read_selected", "search_code"}
ENVIRONMENT = re.compile(r"\s*<environment_context>(?:(?!</?environment_context>).)*</environment_context>\s*", re.DOTALL)


def inventory(request, available):
    tools = [*request.get("tools", []),
             *(tool for frame in request["input"] for tool in frame.get("tools", []))]
    if any(tool.get("type") == "tool_search" for tool in tools):
        raise ValueError("Unexpected provider tool discovery")
    shell = [tool for tool in tools if tool.get("name") == "functions"]
    if len(shell) != 1 or shell[0].get("type") != "namespace" or not any(
            tool.get("type") == "function" and tool.get("name") == "exec_command"
            for tool in shell[0].get("tools", [])):
        raise ValueError("Shell execution must be available in both arms")
    if any(tool.get("name", "").startswith(ASTROGRAPH + "__") for tool in tools):
        raise ValueError("Unexpected flat Astrograph function definition")
    definitions = [tool for tool in tools if tool.get("name") == ASTROGRAPH]
    if not available:
        if definitions:
            raise ValueError("Astrograph namespace in the shell arm")
        return None
    if len(definitions) != 1 or definitions[0].get("type") != "namespace":
        raise ValueError("Expected one Astrograph namespace")
    namespace = definitions[0]
    functions = namespace.get("tools", [])
    if (len(functions) != 3 or {fn.get("name") for fn in functions} != FUNCTIONS
            or any(fn.get("type") != "function" for fn in functions)):
        raise ValueError("Astrograph tool definitions differ")
    raw = json.dumps(namespace, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def verify(request, prompt, model, effort, expected):
    user = [item for item in request["input"] if item.get("role") == "user"]
    if len(user) != 2 or any(item.get("type") != "message" or len(item.get("content", [])) != 1
                             or item["content"][0].get("type") != "input_text" for item in user):
        raise ValueError("Expected the environment frame and one plain user question")
    environment, question = (item["content"][0].get("text", "") for item in user)
    if not ENVIRONMENT.fullmatch(environment) or question != prompt:
        raise ValueError("First provider request differs from the frozen prompt")
    if request["model"] != model or request["reasoning"]["effort"] != effort:
        raise ValueError("First provider request differs from the frozen settings")
    observed = inventory(request, available=expected is not None)
    if observed != expected:
        raise ValueError("First provider request differs from the frozen tool definitions")


def user_question(slot):
    return json.loads((slot / "plan.json").read_bytes())["argv"][-1]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("direct", type=Path)
    parser.add_argument("shell", type=Path)
    args = parser.parse_args()
    _, (direct,), calls = guidance.requests(args.direct)
    assert not calls
    digest = inventory(direct, available=True)
    verify(direct, user_question(args.direct), direct["model"], direct["reasoning"]["effort"], digest)
    _, shell, calls = guidance.requests(args.shell)
    assert not any(call.get("tool_namespace") == ASTROGRAPH for call in calls)
    shell_first = shell[0]
    verify(shell_first, user_question(args.shell), shell_first["model"],
           shell_first["reasoning"]["effort"], None)
    altered = deepcopy(direct)
    frames = [altered, *altered["input"]]
    namespace = next(tool for frame in frames for tool in frame.get("tools", [])
                     if tool.get("name") == ASTROGRAPH)
    namespace["tools"][0]["parameters"]["required"] = []
    try:
        verify(altered, user_question(args.direct), direct["model"],
               direct["reasoning"]["effort"], digest)
    except ValueError:
        pass
    else:
        raise AssertionError("Changed tool parameter definition accepted")
    print(json.dumps({"direct_inventory":digest,"shell_inventory":None,"changed_definition_rejected":True}))
