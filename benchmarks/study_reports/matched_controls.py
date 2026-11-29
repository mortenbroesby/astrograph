"""Run the original matched study's two public, in-memory rejections."""
import json
from pathlib import Path
import sys

source = Path(__file__).resolve().parents[1] / "zustand-heldout" / "matched"
sys.path.insert(0, str(source))
from check_private import omitted_slot_control, wrong_source_control

if __name__ == "__main__":
    print(json.dumps({"wrong_source": wrong_source_control(source), "omitted_slot": omitted_slot_control(source)}))
