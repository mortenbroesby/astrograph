"""Summarize wording effects from eight independently verified attempts."""

from hashlib import sha256


def bind_question(transport, plan):
    """Call after the transport audit checks the raw first request against this plan."""
    question = plan["argv"][-1]
    digest = sha256(question.encode()).hexdigest()
    if digest != plan["question_sha256"]:
        raise ValueError("Frozen plan question digest differs")
    if transport.get("first_request") is not True:
        return transport
    if "question_sha256" in transport:
        raise ValueError("Transport already claims a question binding")
    return transport | {"question_sha256": digest}


def summarize(roster, assessed):
    expected_slots = list(range(1, 9))
    if [row["slot"] for row in roster] != expected_slots or len(assessed) != 8:
        raise ValueError("Retain all eight planned slots in their frozen order")
    if any(type(row["slot"]) is not int for row in [*roster, *assessed]):
        raise ValueError("Slot IDs must be integers")
    by_slot = {row["slot"]: row for row in assessed}
    if set(by_slot) != set(expected_slots):
        raise ValueError("Scored slot IDs differ from the frozen roster")
    pairs = []
    cases = set()
    for first, second in zip(roster[::2], roster[1::2], strict=True):
        case = (first["control"], first["source_version"])
        if (case in cases or case != (second["control"], second["source_version"])
                or first["source_pin"] != second["source_pin"]):
            raise ValueError("Wording comparison has unmatched or repeated source cases")
        cases.add(case)
        if ({type(plan["revised_question"]) for plan in (first, second)} != {bool}
                or first["revised_question"] == second["revised_question"]
                or first["question_sha256"] == second["question_sha256"]):
            raise ValueError("Each pair must contain each wording once")
        original, revised = (second, first) if first["revised_question"] else (first, second)
        original_result = attempt(original, by_slot[original["slot"]])
        revised_result = attempt(revised, by_slot[revised["slot"]])
        pairs.append(dict(control=case[0], version=case[1],
                          original=original_result, revised=revised_result))
    expected_cases = {(control, version) for control in ("signal-garden", "pond")
                      for version in ("original", "edited")}
    if cases != expected_cases:
        raise ValueError("Wording comparison differs from the frozen case grid")
    original_count = sum(pair["original"]["grounded"] for pair in pairs)
    revised_count = sum(pair["revised"]["grounded"] for pair in pairs)
    protocol_verified = all(pair[key]["protocol_verified"]
                            for pair in pairs for key in ("original", "revised"))
    return dict(pairs=pairs, retained_attempts=len(assessed), original_grounded=original_count,
                revised_grounded=revised_count, protocol_verified=protocol_verified,
                citation_signal=protocol_verified and revised_count == len(pairs)
                and revised_count > original_count)


def attempt(plan, result):
    if (result["interaction"], result["variant"], result["arm"], result["source_manifest_sha256"]) != (
            plan["control"], plan["source_version"], "candidate", plan["source_pin"]["manifest_sha256"]):
        raise ValueError("Assessment differs from the frozen case, arm or source")
    state = result["terminal"]["state"]
    grounded = result["grounded"]
    if type(grounded) is not bool or (grounded and (state != "completed" or not result.get("answer_sha256"))):
        raise ValueError("Grounded judgment is missing its completed answer")
    transport = result["transport"]
    calls = transport.get("astrograph_calls")
    spans = transport.get("exact_spans")
    first = transport.get("first_request") is True
    if first and transport.get("question_sha256") != plan["question_sha256"]:
        raise ValueError("Authenticated request differs from the frozen question")
    audited = ((state != "completed" or bool(result.get("answer_sha256")))
               and first and "delivery_error" not in transport
               and isinstance(calls, dict) and isinstance(spans, list))
    return dict(state=state, grounded=grounded, protocol_verified=audited,
                natural_use=bool(calls) if audited else None,
                first_tool=transport.get("first_tool") if audited else None,
                exact_astrograph_spans=len(spans) if audited else None)
