import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import pytest

from qaraqalpaq import detect, lower, normalize_latin, to_cyrillic, to_latin, upper

F = json.loads((pathlib.Path(__file__).parent / "fixtures.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("cyr,lat", F["roundtrip"])
def test_cyr_to_lat(cyr, lat):
    assert to_latin(cyr) == lat


@pytest.mark.parametrize("cyr,lat", F["roundtrip"])
def test_lat_to_cyr(cyr, lat):
    assert to_cyrillic(lat) == cyr


@pytest.mark.parametrize("cyr,lat", F["to_latin_only"])
def test_to_latin_only(cyr, lat):
    assert to_latin(cyr) == lat


@pytest.mark.parametrize("src,out", F["normalize"])
def test_normalize(src, out):
    assert normalize_latin(src) == out


@pytest.mark.parametrize("src,out", F["old_to_cyrillic"])
def test_old_to_cyrillic(src, out):
    assert to_cyrillic(src) == out


@pytest.mark.parametrize("src,out", F["upper"])
def test_upper(src, out):
    assert upper(src) == out


@pytest.mark.parametrize("src,out", F["lower"])
def test_lower(src, out):
    assert lower(src) == out


@pytest.mark.parametrize("src,out", F["detect"])
def test_detect(src, out):
    assert detect(src) == out
