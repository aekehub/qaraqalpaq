import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import pytest

from qaraqalpaq import needs_restore, restore, to_latin

CASES = json.loads((pathlib.Path(__file__).parent / "restore_cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("src,want", [
    ("каракалпакстан нокис шымбай", "қарақалпақстан нөкис шымбай"),
    ("Каракалпакстан Республикасы, Нокис каласы.", "Қарақалпақстан Республикасы, Нөкис қаласы."),
    ("Ен улкен кала", "Ең үлкен қала"),
    ("Nokis qalasi", "Nókis qalası"),
    ("Қарақалпақстан келди", "Қарақалпақстан келди"),      # already correct: untouched
    ("https://example.uz/nokis", "https://example.uz/nokis"),  # links untouched
])
def test_examples(src, want):
    assert restore(src) == want


def test_restore_then_latin():
    assert to_latin(restore("каракалпакстан нокис шымбай")) == "qaraqalpaqstan nókis shımbay"


def test_needs_restore():
    assert needs_restore("нокис") == {"cyrillic": True, "latin": False}
    assert needs_restore("нөкис") == {"cyrillic": False, "latin": False}
    assert needs_restore("Nokis qalasi") == {"cyrillic": False, "latin": True}


@pytest.mark.parametrize("group", ["auto", "on", "heldout"])
def test_recorded(group):
    mode = "auto" if group == "auto" else "on"
    for src, want in CASES[group]:
        assert restore(src, mode) == want
