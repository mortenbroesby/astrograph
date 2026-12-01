"""Project exact source citations and bind them to authenticated tool evidence."""
from pathlib import Path
import re
from urllib.parse import unquote

RANGE = re.compile(r"(?P<path>.+?)(?:#L(?P<anchor>[1-9]\d*)(?:-L(?P<last_anchor>[1-9]\d*))?|:(?P<line>[1-9]\d*)(?:[-–](?P<last_line>[1-9]\d*))?)$")
LINK = re.compile(r"\[[^\]\n]+\]\((?:<([^<>\n]+)>|([^\s()]+))\)")
CODE = re.compile(r"(?<!`)`([^`\n]+)`(?!`)")


def cite(destination, root):
    """Use only the location encoded by the final answer itself."""
    matched = RANGE.fullmatch(unquote(destination))
    if not matched:
        raise ValueError("No exact source line in the citation")
    path = (root / matched["path"]).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError("Citation is outside the current checkout")
    first = int(matched["anchor"] or matched["line"])
    last = int(matched["last_anchor"] or matched["last_line"] or first)
    if not 1 <= first <= last <= len(path.read_bytes().splitlines()):
        raise ValueError("Citation range is outside the current file")
    return dict(path=path.relative_to(root).as_posix(), start=first, end=last)


def project(raw, claim_ranges, root):
    """Project independently selected claim spans without editing the answer."""
    claims = []
    for first, last in claim_ranges:
        if not (type(first) is int and type(last) is int and 0 <= first < last <= len(raw)):
            raise ValueError("Invalid answer byte range")
        text = raw[first:last].decode()
        citations = [cite(item.group(1) or item.group(2), root) for item in LINK.finditer(text)]
        for item in CODE.findall(LINK.sub("", text)):
            match = RANGE.fullmatch(unquote(item))
            if match and Path(match["path"]).suffix and "://" not in match["path"]:
                coordinate = cite(item, root)
                if coordinate not in citations:
                    citations.append(coordinate)
        if not citations:
            raise ValueError("Claim has no supported citation syntax")
        claims.append(dict(text=text, citations=citations))
    return dict(claims=claims)


def cited_tool_evidence(answer, audit, facts, exact_spans, shell_lines=()):
    """Join source delivery only to citations that independently support a frozen fact."""
    matched = []
    shell = {tuple(location) for location in shell_lines}
    for fact in facts:
        indices = audit["supporting_claim_indices"][fact["id"]]
        if not indices:
            continue
        path = fact["path"]
        citations = [(index, cite) for index in indices
                     for cite in answer["claims"][index]["citations"] if cite["path"] == path]
        for line_alternative, byte_alternative in zip(fact["alternatives"], fact["byte_alternatives"], strict=True):
            anchors = list(zip(line_alternative, byte_alternative, strict=True))
            covered = {line for _, cite in citations for line in range(cite["start"], cite["end"] + 1)}
            if any(not set(range(first, last + 1)) <= covered for (first, last), _ in anchors):
                continue
            for (first, last), (begin, end) in anchors:
                supporting = sorted({index for index, cite in citations
                                     if cite["start"] <= first <= last <= cite["end"]})
                if not supporting:
                    continue
                delivered = [span for span in exact_spans if span["path"] == path
                             and span["start_byte"] <= begin < end <= span["end_byte"]]
                if delivered:
                    overlap = all((path, line) in shell for line in range(first, last + 1))
                    matched.append(dict(fact=fact["id"], claims=supporting, path=path,
                                        lines=[first, last], bytes=[begin, end], spans=delivered,
                                        shell_overlap=overlap, unique_contribution="unknown"))
    return matched
