"""MCP server: lets Claude and other AI assistants work with the Karakalpak language.

Run:   qaraqalpaq-mcp          (after  pip install "qaraqalpaq[mcp]")
or:    python -m qaraqalpaq.mcp_server

Tools
  convert_text     Cyrillic <-> Latin (2016), with missing letters restored
  restore_letters  put back қ ғ ң ө ү ў ә ҳ / á ǵ ı ń ó ú typed as plain letters
  fix_old_latin    old apostrophe Latin (A'jiniyaz) -> 2016 Latin (Ájiniyaz)
  detect_script    which alphabet a text uses, and whether letters look missing
  convert_files    convert a Word/Excel/PowerPoint/text file or a whole folder on this computer

The server only reads the files it is asked to convert and only writes new files: it never
changes or deletes the originals, and refuses to replace an existing file unless asked to.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Annotated, Literal

try:
    from mcp.server.mcpserver import MCPServer
    from mcp.server.mcpserver.exceptions import ToolError
    from mcp.types import ToolAnnotations
except ImportError as e:  # pragma: no cover - only without the optional dependency
    raise SystemExit(
        "The MCP server needs the 'mcp' package (version 2).\n"
        'Install it with:  pip install "qaraqalpaq[mcp]"\n'
        f"({e})"
    )
from pydantic import BaseModel, Field

from . import __version__, detect, needs_restore, normalize_latin, restore, to_cyrillic, to_latin
from .files import SUPPORTED, convert_path

MAX_TEXT = 1_000_000  # characters per call; longer texts belong in a file

INSTRUCTIONS = """\
Tools for the Karakalpak language (qaraqalpaq tili), written in Cyrillic or in the 2016 Latin
alphabet (Á Ǵ Í/ı Ń Ó Ú, Sh, Ch, W, Q, X, H).
Use them instead of converting Karakalpak by hand: the letters қ/к, ғ/г, ң/н, ө/о, ү/у, ә/а, ы/и
are easy to get wrong.
- Text typed on a Russian keyboard (каракалпакстан нокис) or Latin without accents (Nokis qalasi)
  is missing letters: restore_letters fixes it (about 99% of words), convert_text does it automatically.
- Files: convert_files writes a converted copy next to the original and never changes the original.
- Only Karakalpak is handled; Uzbek, Kazakh or Russian text should not be passed in."""

mcp = MCPServer(
    name="qaraqalpaq",
    title="Qaraqalpaq — Karakalpak language tools",
    instructions=INSTRUCTIONS,
    version=__version__,
    website_url="https://github.com/aekehub/qaraqalpaq",
)

class ConvertResult(BaseModel):
    result: str = Field(description="The converted text.")
    to: Literal["latin", "cyrillic"] = Field(description="The alphabet of the result.")
    letters_restored: bool = Field(description="Whether missing Karakalpak letters were put back.")


class TextResult(BaseModel):
    result: str
    changed: bool = Field(description="Whether anything in the text was changed.")


class MissingLetters(BaseModel):
    cyrillic: bool = Field(description="Cyrillic words have none of қ ғ ң ө ү ў ә ҳ (Russian keyboard).")
    latin: bool = Field(description="Latin words have none of á ǵ ı ń ó ú (typed without accents).")


class ScriptResult(BaseModel):
    script: Literal["cyrillic", "latin", "none"]
    missing_letters: MissingLetters


class ConvertedFile(BaseModel):
    source: str
    output: str


class FailedFile(BaseModel):
    source: str
    error: str


class FilesResult(BaseModel):
    converted: list[ConvertedFile]
    skipped: list[str] = Field(description="Files of other types that were left out (images, PDF, ...).")
    errors: list[FailedFile]
    summary: str


READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True,
                            open_world_hint=False)

Text = Annotated[str, Field(description="Karakalpak text (Cyrillic or Latin).", max_length=MAX_TEXT)]
Restore = Annotated[
    Literal["auto", "on", "off"],
    Field(description="Restore missing Karakalpak letters first. auto: only if the text has none of "
                      "them (typed on a Russian keyboard / without accents); on: always; off: never."),
]


def _check_text(text: str) -> None:
    if not isinstance(text, str):
        raise ToolError("text must be a string")
    if len(text) > MAX_TEXT:
        raise ToolError(f"text is too long ({len(text)} characters, limit {MAX_TEXT}); "
                        "save it to a .txt file and use convert_files")


@mcp.tool(title="Convert Karakalpak text", annotations=READ_ONLY)
def convert_text(
    text: Text,
    to: Annotated[Literal["auto", "latin", "cyrillic"],
                  Field(description="Target alphabet. auto: Cyrillic becomes Latin and Latin becomes Cyrillic.")] = "auto",
    restore_missing: Restore = "auto",
) -> ConvertResult:
    """Convert Karakalpak text between Cyrillic and the 2016 Latin alphabet.

    Missing letters are restored first by default, so 'каракалпакстан нокис' gives
    'qaraqalpaqstan nókis'. Links and e-mail addresses are left as they are.
    """
    _check_text(text)
    fixed = text if restore_missing == "off" else restore(text, restore_missing)
    script = detect(fixed)
    target = to if to != "auto" else ("latin" if script == "cyrillic" else "cyrillic")
    result = to_latin(fixed) if target == "latin" else to_cyrillic(fixed)
    return ConvertResult(result=result, to=target, letters_restored=fixed != text)


@mcp.tool(title="Restore missing Karakalpak letters", annotations=READ_ONLY)
def restore_letters(
    text: Text,
    mode: Annotated[Literal["on", "auto"],
                    Field(description="on: restore every word (default). auto: leave the text alone "
                                      "if it already has Karakalpak letters.")] = "on",
) -> TextResult:
    """Put back Karakalpak letters in text typed without them, keeping the alphabet.

    Cyrillic from a Russian keyboard: к г н о у а х -> қ ғ ң ө ү/ў ә ҳ where needed
    ('Ен улкен кала' -> 'Ең үлкен қала'). Latin without accents: a g i n o u -> á ǵ ı ń ó ú
    ('Nokis qalasi' -> 'Nókis qalası'). About 99% of words come out right; names and foreign
    words may need a check.
    """
    _check_text(text)
    result = restore(text, mode)
    return TextResult(result=result, changed=result != text)


@mcp.tool(title="Fix old apostrophe Latin", annotations=READ_ONLY)
def fix_old_latin(text: Text) -> TextResult:
    """Convert Karakalpak Latin with apostrophes (2009 style: A'jiniyaz, jan'a, O'zbekstan)
    to the current 2016 alphabet (Ájiniyaz, jańa, Ózbekstan)."""
    _check_text(text)
    result = normalize_latin(text)
    return TextResult(result=result, changed=result != text)


@mcp.tool(title="Detect Karakalpak alphabet", annotations=READ_ONLY)
def detect_script(text: Text) -> ScriptResult:
    """Tell whether a text is Cyrillic or Latin, and whether its Karakalpak letters look missing
    (typed on a Russian keyboard or without accents)."""
    _check_text(text)
    need = needs_restore(text)
    return ScriptResult(script=detect(text) or "none",
                        missing_letters=MissingLetters(cyrillic=need["cyrillic"], latin=need["latin"]))


@mcp.tool(
    title="Convert Karakalpak files or folders",
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True,
                                open_world_hint=False),
)
def convert_files(
    path: Annotated[str, Field(description="Absolute path of a file or folder on this computer. "
                                           f"Supported: {', '.join(sorted(SUPPORTED))}.")],
    to: Annotated[Literal["auto", "latin", "cyrillic", "fix", "restore"],
                  Field(description="latin / cyrillic; auto flips each file; fix: old apostrophe Latin "
                                    "-> 2016; restore: only put back missing letters.")] = "auto",
    output_path: Annotated[str | None, Field(description="Where to write. Default: next to the input, "
                                                         "e.g. Hisobot.docx or Folder_latin/.")] = None,
    restore_missing: Restore = "auto",
    rename_files: Annotated[bool, Field(description="Also convert Cyrillic file and folder names to Latin.")] = True,
    overwrite: Annotated[bool, Field(description="Replace an existing output file or a non-empty output "
                                                 "folder. Only set this if the user asked for it.")] = False,
) -> FilesResult:
    """Convert a Word (.docx), Excel (.xlsx), PowerPoint (.pptx) or text file (.txt .md .csv .tsv
    .srt .vtt .html), or every such file in a folder, keeping formatting, tables and formulas.

    Writes converted copies and returns their paths; the originals are never changed.
    Other files in a folder (images, PDF, ...) are skipped and listed.
    """
    src = Path(path).expanduser()
    if not src.is_absolute():
        raise ToolError(f"path must be absolute, got: {path}")
    if not src.exists():
        raise ToolError(f"not found: {src}")
    if src.is_file() and src.suffix.lower() not in SUPPORTED:
        raise ToolError(f"unsupported file type {src.suffix or '(none)'}; supported: {', '.join(sorted(SUPPORTED))}")
    dst = Path(output_path).expanduser() if output_path else None
    if dst is not None and not dst.is_absolute():
        raise ToolError(f"output_path must be absolute, got: {output_path}")
    try:
        results = convert_path(src, dst, mode=to, rename=rename_files, restore=restore_missing,
                               overwrite=overwrite)
    except FileExistsError as e:
        raise ToolError(f"{e}. Choose another output_path, or set overwrite=true if the user wants to replace it.")
    except (ValueError, OSError) as e:
        raise ToolError(str(e))
    converted = [ConvertedFile(source=str(r.source), output=str(r.target)) for r in results if r.status == "ok"]
    skipped = [str(r.source) for r in results if r.status == "skipped"]
    errors = [FailedFile(source=str(r.source), error=r.status[len("error: "):])
              for r in results if r.status.startswith("error")]
    return FilesResult(converted=converted, skipped=skipped, errors=errors,
                       summary=f"{len(converted)} converted, {len(skipped)} skipped, {len(errors)} failed")


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    if len(sys.argv) > 1 and sys.argv[1] == "--version":
        print(f"qaraqalpaq-mcp {__version__}")
        return
    mcp.run()  # stdio


if __name__ == "__main__":
    main()
