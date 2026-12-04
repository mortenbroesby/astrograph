"""Check a Markdown PR description against the repository's default template."""
import argparse
import json
import re
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / ".github/pull_request_template.md"
HEADING = re.compile(r"^##[ \t]+(.+?)\s*$", re.MULTILINE)
FIELD = re.compile(r"^[-*] \*\*(.+?)\*\*[ \t]*(?:—|–|:|-)?[ \t]*", re.MULTILINE)
CONFIDENCE = re.compile(r"^(100(?:\.0+)?|[0-9]{1,2}(?:\.[0-9]+)?)\s*%")
PLACEHOLDER = re.compile(r"(?:tbd|todo|fixme|pending|\.\.\.|…)[.! ]*", re.IGNORECASE)


def blocks(pattern, text):
    matches = list(pattern.finditer(text))
    result = {}
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        result[match[1].strip()] = text[match.end():end].strip()
    return result


def filled(text):
    return bool(re.search(r"[^\W_]", text)) and not PLACEHOLDER.fullmatch(text.strip())


def visible_markdown(body):
    visible = re.sub(r"<!--.*?(?:-->|$)", "", body, flags=re.DOTALL)
    # Quoted Markdown examples inside fences cannot supply a required heading.
    lines = []
    fence = ""
    for line in visible.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence:
            lines.append("    " + line)
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
        else:
            lines.append(line)
            if marker:
                fence = marker[1]
    return "\n".join(lines)


def errors(body):
    template = blocks(HEADING, TEMPLATE.read_text(encoding="utf-8"))
    sections = blocks(HEADING, visible_markdown(body))
    for title, instructions in template.items():
        content = sections.get(title, "")
        if not filled(content):
            yield f"Complete the '{title}' section."
            continue
        answers = blocks(FIELD, content)
        for label, prompt in blocks(FIELD, instructions).items():
            answer = answers.get(label, "")
            if not filled(answer) or (prompt and prompt in answer):
                yield f"Replace the '{label}' prompt with your assessment."
            elif label.startswith("Delivery confidence"):
                percent = CONFIDENCE.match(answer)
                if not percent or not filled(answer[percent.end():].strip(" .,:—–-")):
                    yield f"Start '{label}' with 0–100% and explain the evidence or gap."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("body_file", nargs="?", type=Path)
    inputs.add_argument("--event", type=Path, help="GitHub pull_request event JSON")
    args = parser.parse_args()
    if args.event:
        event = json.loads(args.event.read_text(encoding="utf-8"))
        body = event["pull_request"]["body"] or ""
    else:
        body = args.body_file.read_text(encoding="utf-8")
    problems = list(errors(body))
    for problem in problems:
        print(problem, file=sys.stderr)
    return int(bool(problems))


if __name__ == "__main__":
    sys.exit(main())
