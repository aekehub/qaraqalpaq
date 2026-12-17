import html
import json
import pathlib
import sys
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from qaraqalpaq.files import OFFICE_PARTS, _XML_TEXT_RE, convert_path

HERE = pathlib.Path(__file__).parent
EXPECTED = json.loads((HERE / "files_expected.json").read_text(encoding="utf-8"))


def _texts(path: pathlib.Path):
    ext = path.suffix.lower()
    if ext not in OFFICE_PARTS:
        return path.read_text(encoding="utf-8")
    z = zipfile.ZipFile(path)
    out = []
    for name in sorted(z.namelist()):
        if OFFICE_PARTS[ext].match(name):
            out += [html.unescape(m.group(3)) for m in _XML_TEXT_RE.finditer(z.read(name).decode())]
    return out


def test_folder(tmp_path):
    results = convert_path(HERE / "samples" / "Ҳүжжетлер", tmp_path / "out")
    assert sum(r.status == "ok" for r in results) == 5
    assert [r.source.name for r in results if r.status == "skipped"] == ["сурет.png"]
    got = {p.relative_to(tmp_path / "out").as_posix(): _texts(p)
           for p in sorted((tmp_path / "out").rglob("*")) if p.is_file()}
    assert got == EXPECTED


def test_office_files_stay_valid_zip(tmp_path):
    convert_path(HERE / "samples" / "Ҳүжжетлер", tmp_path / "out")
    for p in (tmp_path / "out").rglob("*.*x"):
        assert zipfile.ZipFile(p).testzip() is None


def test_roundtrip_docx(tmp_path):
    src = HERE / "samples" / "Ҳүжжетлер" / "Ҳисобот.docx"
    convert_path(src, tmp_path / "lat.docx", mode="latin")
    convert_path(tmp_path / "lat.docx", tmp_path / "cyr.docx", mode="cyrillic")
    assert _texts(tmp_path / "cyr.docx") == _texts(src)
