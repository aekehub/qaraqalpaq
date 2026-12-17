"""The MCP server, tested the way Claude uses it: started as a process and called over stdio."""

import html
import pathlib
import shutil
import sys
import zipfile

import pytest

try:
    from importlib.metadata import version
    if int(version("mcp").split(".")[0]) < 2:
        pytest.skip("needs mcp>=2", allow_module_level=True)
except Exception:  # mcp not installed: the MCP server is an optional extra
    pytest.skip("mcp is not installed", allow_module_level=True)
import anyio  # noqa: E402  (installed with mcp)
from mcp.client import Client  # noqa: E402
from mcp.client.stdio import StdioServerParameters  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "tests" / "samples" / "Ҳүжжетлер"


def run(calls):
    """Start the server once, run `calls(client)` and return what it returns."""
    params = StdioServerParameters(command=sys.executable, args=["-m", "qaraqalpaq.mcp_server"], cwd=str(ROOT))

    async def main():
        async with Client(params) as c:
            return await calls(c)

    return anyio.run(main)


def call(name, args):
    async def go(c):
        return await c.call_tool(name, args)
    return run(go)


def ok(name, args):
    r = call(name, args)
    assert not r.is_error, r.content[0].text if r.content else r
    return r.structured_content


def err(name, args):
    r = call(name, args)
    assert r.is_error, r.structured_content
    return r.content[0].text


def test_lists_tools_with_schemas():
    async def go(c):
        return await c.list_tools()
    tools = {t.name: t for t in run(go).tools}
    assert set(tools) == {"convert_text", "restore_letters", "fix_old_latin", "detect_script", "convert_files"}
    for t in tools.values():
        assert t.description and t.input_schema["type"] == "object" and t.output_schema
    assert tools["convert_text"].annotations.read_only_hint is True
    assert tools["convert_files"].annotations.destructive_hint is False


def test_convert_text_restores_and_converts():
    assert ok("convert_text", {"text": "каракалпакстан нокис шымбай"}) == {
        "result": "qaraqalpaqstan nókis shımbay", "to": "latin", "letters_restored": True}
    assert ok("convert_text", {"text": "Nókis qalası", "to": "cyrillic"})["result"] == "Нөкис қаласы"
    assert ok("convert_text", {"text": "Нокис", "restore_missing": "off"})["result"] == "Nokis"
    assert ok("convert_text", {"text": "Сайт: https://example.uz/nokis"})["result"] == "Sayt: https://example.uz/nokis"


def test_text_tools():
    assert ok("restore_letters", {"text": "Ен улкен кала"}) == {"result": "Ең үлкен қала", "changed": True}
    assert ok("restore_letters", {"text": "Nokis qalasi"})["result"] == "Nókis qalası"
    assert ok("restore_letters", {"text": "Қарақалпақстан", "mode": "auto"})["changed"] is False
    assert ok("fix_old_latin", {"text": "A'jiniyaz, jan'a"}) == {"result": "Ájiniyaz, jańa", "changed": True}
    assert ok("detect_script", {"text": "нокис"}) == {
        "script": "cyrillic", "missing_letters": {"cyrillic": True, "latin": False}}
    assert ok("detect_script", {"text": "2026"})["script"] == "none"


def test_empty_and_unusual_text():
    assert ok("convert_text", {"text": ""})["result"] == ""
    assert ok("restore_letters", {"text": "123 !? 😀"})["changed"] is False
    assert ok("convert_text", {"text": "ЧАЙХАНА\nШымбай\t«Әжинияз»"})["result"] == "CHAYXANA\nShımbay\t«Ájiniyaz»"


def test_bad_arguments_are_clear_errors():
    assert "Input should be" in err("convert_text", {"text": "x", "to": "greek"})
    assert "text" in err("convert_text", {})
    assert "1000000" in err("restore_letters", {"text": "а" * 1_000_001})


def test_convert_files_single(tmp_path):
    src = tmp_path / "Ҳисобот.docx"
    shutil.copy(SAMPLES / "Ҳисобот.docx", src)
    before = src.read_bytes()
    out = ok("convert_files", {"path": str(src)})
    assert out["summary"] == "1 converted, 0 skipped, 0 failed"
    target = pathlib.Path(out["converted"][0]["output"])
    assert target.name == "Hisobot.docx" and target.exists()
    assert src.read_bytes() == before                      # original untouched
    assert zipfile.ZipFile(target).testzip() is None       # valid Office file
    text = html.unescape(zipfile.ZipFile(target).read("word/document.xml").decode())
    assert "Qaraqalpaqstan Respublikası" in text
    # a second run must not replace the first result
    assert "already exists" in err("convert_files", {"path": str(src)})
    assert ok("convert_files", {"path": str(src), "overwrite": True})["converted"]


def test_convert_files_folder(tmp_path):
    src = tmp_path / "Ҳүжжетлер"
    shutil.copytree(SAMPLES, src)
    out = ok("convert_files", {"path": str(src), "to": "latin"})
    assert out["summary"] == "5 converted, 1 skipped, 0 failed"
    assert out["skipped"][0].endswith("сурет.png")
    outs = sorted(pathlib.Path(c["output"]).relative_to(tmp_path / "Ҳүжжетлер_latin").as_posix() for c in out["converted"])
    assert outs == ["Hisobot.docx", "Ishki/Prezentaciya.pptx", "Ishki/bet.html", "Keste.xlsx", "xat.txt"]
    assert "not empty" in err("convert_files", {"path": str(src), "to": "latin"})
    assert "outside the source folder" in err("convert_files", {"path": str(src), "output_path": str(src / "out")})


def test_convert_files_restores_letters(tmp_path):
    src = tmp_path / "xat.txt"
    src.write_text("Нокис каласы", encoding="utf-8")
    out = ok("convert_files", {"path": str(src), "to": "restore"})
    assert pathlib.Path(out["converted"][0]["output"]).read_text(encoding="utf-8") == "Нөкис қаласы"


def test_convert_files_errors(tmp_path):
    assert "must be absolute" in err("convert_files", {"path": "relative.docx"})
    assert "not found" in err("convert_files", {"path": str(tmp_path / "nope.docx")})
    (tmp_path / "a.pdf").write_bytes(b"%PDF-1.4")
    assert "unsupported file type .pdf" in err("convert_files", {"path": str(tmp_path / "a.pdf")})
    (tmp_path / "broken.docx").write_bytes(b"not a zip")
    assert err("convert_files", {"path": str(tmp_path / "broken.docx")})
    src = tmp_path / "x.txt"
    src.write_text("Нокис", encoding="utf-8")
    assert "must be absolute" in err("convert_files", {"path": str(src), "output_path": "out.txt"})
    assert "replace the source" in err("convert_files", {"path": str(src), "output_path": str(src), "overwrite": True})


def test_server_survives_errors():
    async def go(c):
        await c.call_tool("convert_files", {"path": "/definitely/not/here.docx"})
        await c.call_tool("convert_text", {"text": "x", "to": "nope"})
        return await c.call_tool("convert_text", {"text": "Нокис"})
    r = run(go)
    assert not r.is_error and r.structured_content["result"] == "Nókis"
