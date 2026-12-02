"""Route the frozen receipt reader to the exact pre-registered stage."""
import shared_inputs  # noqa: F401
import assess
from assess import observe_transport as audit_transport
from paired_report import bind_question


class ReceiptDirectory:
    def __init__(self, stage, number):
        self.stage = stage
        self.slot_name = f"slot-{number}"

    def __truediv__(self, name):
        if name != self.slot_name:
            raise ValueError("Historical reader requested a different receipt")
        return self.stage


def observe(roster_entry, private, plan, settings, unpack):
    stage = private / roster_entry["private_stage"]
    if (stage.parent != private or stage.is_symlink() or str(stage) != plan["stage"]
            or assess.trial.sha(stage / "plan.json") != roster_entry["plan_sha256"]
            or assess.trial.read(stage / "plan.json") != plan
            or roster_entry["slot"] != plan["slot"]
            or roster_entry["question_sha256"] != plan["question_sha256"]):
        raise ValueError("Receipt differs from the frozen stage, plan or prompt")
    directory = ReceiptDirectory(stage, plan["slot"])
    transport, shell = audit_transport(directory, plan, settings, unpack)
    return bind_question(transport, plan), shell
