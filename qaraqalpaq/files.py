"""Convert whole files and folders: .txt .md .csv .srt .html, Word, Excel, PowerPoint.

    from qaraqalpaq.files import convert_bytes, convert_path
    convert_path("Hujjetler/", "Hujjetler_latin/", mode="latin")
"""

from __future__ import annotations

import html
import io
import os
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape as _xml_escape

from .core import detect, normalize_latin, to_cyrillic, to_latin
from .restore import fixer

TEXT_EXT = {".txt", ".md", ".csv", ".tsv", ".srt", ".vtt"}
HTML_EXT = {".html", ".htm"}
OFFICE_PARTS = {
    ".docx": re.compile(r"^word/(document|header\d*|footer\d*|footnotes|endnotes|comments)\.xml$"),
    ".xlsx": re.compile(r"^xl/(sharedStrings|worksheets/sheet\d+)\.xml$"),
    ".pptx": re.compile(r"^ppt/(slides/slide\d+|notesSlides/notesSlide\d+)\.xml$"),
}
SUPPORTED = TEXT_EXT | HTML_EXT | set(OFFICE_PARTS)

def keep_script(text: str) -> str:
    """Used by mode="restore": only letters are restored, the script stays."""
    return text


MODES = {"latin": to_latin, "cyrillic": to_cyrillic, "fix": normalize_latin, "restore": keep_script}
SUFFIX = {to_latin: "latin", to_cyrillic: "kirill", normalize_latin: "2016", keep_script: "fixed"}

# Links, e-mails and HTML entities are never converted.
_PROTECT_RE = re.compile(r"(https?://[^\s<>\"']+|www\.[^\s<>\"']+|[\w.+-]+@[\w-]+\.[\w.-]+|&#?\w+;)")
_HTML_SPLIT_RE = re.compile(r"(<script\b.*?</script>|<style\b.*?</style>|<!--.*?-->|<[^>]+>)", re.S | re.I)
_XML_TEXT_RE = re.compile(r"(<(w:t|a:t|t)(?:\s[^>]*)?>)([^<]*)(</\2>)")


def convert_safe(text: str, fn) -> str:
    parts = _PROTECT_RE.split(text)
    return "".join(p if i % 2 else fn(p) for i, p in enumerate(parts))


def _pick(mode: str, sample: str):
    if mode == "auto":
        return to_latin if detect(sample) == "cyrillic" else to_cyrillic
    return MODES[mode]


def _decode(data: bytes) -> str:
    for enc in ("utf-8-sig", "utf-16"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            pass
    return data.decode("cp1251")  # old Windows Cyrillic files


def _convert_html(text: str, fn) -> str:
    parts = _HTML_SPLIT_RE.split(text)
    return "".join(p if i % 2 else convert_safe(p, fn) for i, p in enumerate(parts))


def _xml_texts(xml: str) -> str:
    return " ".join(html.unescape(m.group(3)) for m in _XML_TEXT_RE.finditer(xml))


def _convert_xml(xml: str, fn) -> str:
    def repl(m: re.Match) -> str:
        return m.group(1) + _xml_escape(convert_safe(html.unescape(m.group(3)), fn)) + m.group(4)
    return _XML_TEXT_RE.sub(repl, xml)


def _with_fix(fn, fix):
    return fn if fix is None else (lambda t: fn(fix(t)))


def _convert_office(data: bytes, ext: str, mode: str, restore: str = "auto"):
    parts_re = OFFICE_PARTS[ext]
    zin = zipfile.ZipFile(io.BytesIO(data))
    texts = {i.filename: zin.read(i).decode("utf-8") for i in zin.infolist() if parts_re.match(i.filename)}
    sample = " ".join(_xml_texts(x) for x in texts.values())
    base = _pick(mode, sample)
    fn = _with_fix(base, fixer(sample, "on" if mode == "restore" and restore != "off" else restore))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as zout:
        for info in zin.infolist():
            if info.filename in texts:
                zout.writestr(info, _convert_xml(texts[info.filename], fn).encode("utf-8"))
            else:
                zout.writestr(info, zin.read(info))
    return out.getvalue(), base


def convert_bytes(data: bytes, filename: str, mode: str = "auto", restore: str = "auto"):
    """Convert one file's bytes. Returns (new_bytes, function_used).

    restore: "auto" puts back Karakalpak letters if the document has none of them
    (typed on a Russian keyboard / without accents), "on" always, "off" never.
    Raises ValueError for unsupported file types.
    """
    ext = Path(filename).suffix.lower()
    if ext in OFFICE_PARTS:
        return _convert_office(data, ext, mode, restore)
    if ext in TEXT_EXT or ext in HTML_EXT:
        text = _decode(data)
        visible = _PROTECT_RE.sub(" ", "".join(_HTML_SPLIT_RE.split(text)[::2]) if ext in HTML_EXT else text)
        base = _pick(mode, visible)
        fn = _with_fix(base, fixer(visible, "on" if mode == "restore" and restore != "off" else restore))
        result = _convert_html(text, fn) if ext in HTML_EXT else convert_safe(text, fn)
        return result.encode("utf-8"), base
    raise ValueError(f"unsupported file type: {ext or filename}")


def convert_name(name: str, fn) -> str:
    """Cyrillic file names become Latin; other directions keep the name."""
    if fn is to_cyrillic or fn is keep_script:
        return name
    p = Path(name)
    return fn(p.stem) + p.suffix


def _dir_name(name: str, mode: str) -> str:
    """Folder names: Cyrillic -> Latin unless the target is Cyrillic, so one
    folder keeps one name even when files inside go different ways."""
    if mode in ("cyrillic", "restore"):
        return name
    name = to_latin(name)  # Latin letters pass through unchanged
    return normalize_latin(name) if mode == "fix" else name


@dataclass
class Result:
    source: Path
    target: Path | None
    status: str  # "ok", "skipped" or "error: ..."


def convert_path(src, dst=None, mode: str = "auto", rename: bool = True, restore: str = "auto",
                 overwrite: bool = True) -> list[Result]:
    """Convert a file or a whole folder (recursively).

    dst defaults to  <name>_<latin|kirill|2016>  next to the source.
    Unsupported files in a folder are skipped and listed in the results.
    overwrite=False raises FileExistsError instead of replacing an existing file,
    and refuses an output folder that already has files in it.
    """
    src = Path(src)
    results: list[Result] = []

    if src.is_file():
        data, fn = convert_bytes(src.read_bytes(), src.name, mode, restore)
        if dst is None:
            new = convert_name(src.name, fn) if rename else src.name
            if new == src.name:
                new = f"{src.stem}_{SUFFIX[fn]}{src.suffix}"
            dst = src.with_name(new)
        dst = Path(dst)
        if not overwrite and dst.exists():
            raise FileExistsError(f"output already exists: {dst}")
        if dst.resolve() == src.resolve():
            raise FileExistsError(f"output would replace the source file: {dst}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
        return [Result(src, dst, "ok")]

    if not src.is_dir():
        raise FileNotFoundError(src)

    if dst is None:
        tag = {"latin": "latin", "cyrillic": "kirill", "fix": "2016", "restore": "fixed"}.get(mode, "converted")
        dst = src.with_name(f"{src.name}_{tag}")
    dst = Path(dst)
    if dst.resolve() == src.resolve() or src.resolve() in dst.resolve().parents:
        raise ValueError(f"output folder must be outside the source folder: {dst}")
    if not overwrite and dst.exists() and any(dst.iterdir()):
        raise FileExistsError(f"output folder already exists and is not empty: {dst}")

    for root, dirs, files in os.walk(src):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        rel = Path(root).relative_to(src)
        for name in sorted(files):
            path = Path(root) / name
            if name.startswith(".") or name.startswith("~$") or path.suffix.lower() not in SUPPORTED:
                results.append(Result(path, None, "skipped"))
                continue
            try:
                data, fn = convert_bytes(path.read_bytes(), name, mode, restore)
            except Exception as e:  # broken file: report and continue
                results.append(Result(path, None, f"error: {e}"))
                continue
            out_rel = Path(*[_dir_name(part, mode) if rename else part for part in rel.parts]) if rel.parts else Path()
            target = dst / out_rel / (convert_name(name, fn) if rename else name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            results.append(Result(path, target, "ok"))
    return results
