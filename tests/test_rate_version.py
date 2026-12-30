"""Every prediction says which version of the rules made it, and the scorecard reads the newest version on its own games."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_predictions_carry_the_version_and_the_card_reads_it():
    run, card = (ROOT / "pipeline" / "run.py").read_text(), (ROOT / "tools" / "rate.py").read_text()
    assert re.search(r'^MODEL_V = "\d{4}-\d{2}[a-z]?"', run, re.M)
    assert '"frozen": False, "model_v": MODEL_V,' in run and 'g.get("model_v")' in card
