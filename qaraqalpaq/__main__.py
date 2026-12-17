"""Command line.

    qaraqalpaq "Қарақалпақ тили"                 # text -> Qaraqalpaq tili
    qaraqalpaq --to cyrillic "Nókis"             # -> Нөкис
    qaraqalpaq -i report.docx                    # -> Report_latin.docx / Ҳисобот.docx -> Hisobot.docx
    qaraqalpaq -i Hujjetler/ -o Hujjetler_latin/ # whole folder: docx, xlsx, pptx, txt, md, csv, srt, html
"""

import argparse
import sys

from . import __version__, convert, normalize_latin, to_cyrillic, to_latin
from .files import convert_path


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="qaraqalpaq", description="Karakalpak Cyrillic <-> Latin (2016) converter.")
    p.add_argument("text", nargs="*", help="text to convert (default: read stdin)")
    p.add_argument("-t", "--to", default="auto", choices=["auto", "latin", "cyrillic", "fix"],
                   help="target: latin, cyrillic, auto (detect and flip) or fix (old a' g' -> 2016 á ǵ)")
    p.add_argument("-i", "--input", help="file or folder (.docx .xlsx .pptx .txt .md .csv .srt .html)")
    p.add_argument("-o", "--output", help="output file or folder (default: next to the input)")
    p.add_argument("--keep-names", action="store_true", help="do not transliterate file and folder names")
    p.add_argument("--version", action="version", version=f"qaraqalpaq {__version__}")
    a = p.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if a.input:
        results = convert_path(a.input, a.output, mode=a.to, rename=not a.keep_names)
        ok = [r for r in results if r.status == "ok"]
        for r in results:
            if r.status == "ok":
                print(f"✓ {r.source}  →  {r.target}")
            else:
                print(f"– {r.source}  ({r.status})")
        print(f"{len(ok)} converted, {len(results) - len(ok)} not converted")
        return 0 if ok else 1

    src = " ".join(a.text) if a.text else sys.stdin.read()
    fn = {"auto": convert, "latin": to_latin, "cyrillic": to_cyrillic, "fix": normalize_latin}[a.to]
    result = fn(src)
    sys.stdout.write(result if result.endswith("\n") else result + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
