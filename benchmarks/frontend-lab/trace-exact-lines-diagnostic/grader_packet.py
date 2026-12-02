"""Export only the immutable source, rubric and verbatim shuffled answers for review."""
from pathlib import Path
import shutil
import shared_inputs  # noqa: F401
import assess


def export(directory, private, labels):
    trial = assess.trial
    directory.mkdir(mode=0o700)
    packets = trial.read(private / "blind/answers.json")
    allowed = {"id", "answer", "final_text", "interaction", "variant", "answer_sha256",
               "source_manifest_sha256", "criteria_sha256"}
    if len(packets) != 8 or any(set(packet) != allowed for packet in packets):
        raise ValueError("Blind packet schema differs from frozen rubric")
    if len({p["id"] for p in packets}) != 8:
        raise ValueError("Blind IDs are not unique")
    for p in packets:
        text = p["final_text"]
        if (trial.digest(text.encode()) if text is not None else None) != p["answer_sha256"]:
            raise ValueError("Answer bytes differ from bound digest")
    for control, task in trial.read(assess.qualification.LABELS)["interactions"].items():
        for version in ("original", "edited"):
            source = labels / control / version
            trial.verify_source(source, version, task)
            target = directory / "sources" / control / version
            shutil.copytree(source, target)
            trial.verify_source(target, version, task)
    shutil.copyfile(private / "blind/answers.json", directory / "answers.json")
    source_labels = trial.read(assess.qualification.LABELS)
    for item in source_labels["interactions"].values():
        del item["question"]
    trial.write(directory / "source-labels.json", source_labels)
    shutil.copyfile(assess.qualification.HERE / "grading.md", directory / "grading.md")
