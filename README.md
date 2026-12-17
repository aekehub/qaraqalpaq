# qaraqalpaq · Қарақалпақ ⇄ Qaraqalpaq

Open-source toolkit for the **Karakalpak language** (qaraqalpaq tili):

- **Cyrillic ⇄ Latin (2016)** conversion: Қарақалпақстан ⇄ Qaraqalpaqstan
- **Old Latin → 2016 Latin** fix: `A'jiniyaz`, `jan'a`, `Oʻzbekstan` → `Ájiniyaz`, `jańa`, `Ózbekstan`
- **Correct case rules**: `ı` ⇄ `Í` (Python's own `"ı".upper()` returns `I`, which is wrong for Karakalpak)
- **Whole files and folders**: Word, Excel, PowerPoint, .txt .md .csv .srt .html — formatting, tables and formulas are kept, file names are converted too
- **Keyboard layouts** for Windows and macOS: AltGr / Option + `a g i n o u` → `á ǵ ı ń ó ú`
- **Python package**, **JavaScript library** (browser + Node) and an **offline web page**, all tested against the same test cases

> 🌐 Live demo: `https://aekehub.github.io/qaraqalpaq/`

---

## Python

```bash
pip install git+https://github.com/aekehub/qaraqalpaq
```

```python
from qaraqalpaq import to_latin, to_cyrillic, normalize_latin, convert, upper

to_latin("Қарақалпақстан Республикасы")    # 'Qaraqalpaqstan Respublikası'
to_cyrillic("Nókis qalası")                 # 'Нөкис қаласы'
normalize_latin("A'jiniyaz, jan'a")         # 'Ájiniyaz, jańa'
convert("Шымбай")                           # auto-detects the script -> 'Shımbay'
upper("ıssı")                               # 'ÍSSÍ'
```

Command line:

```bash
python -m qaraqalpaq "Қарақалпақ тили"            # Qaraqalpaq tili
python -m qaraqalpaq --to cyrillic "Nókis"        # Нөкис
python -m qaraqalpaq --to fix -i old.txt -o new.txt
```

## Files and folders

**In the browser:** open the demo page and drop documents or a whole folder onto it. One file downloads right away; several files come back as one .zip with the same folder structure. Nothing is uploaded — conversion happens on your computer.

**In the terminal:**

```bash
qaraqalpaq -i Ҳисобот.docx                       # -> Hisobot.docx next to it
qaraqalpaq -i Ҳүжжетлер/                          # -> Ҳүжжетлер_converted/ with all files converted
qaraqalpaq --to latin -i Docs/ -o Docs_latin/     # choose direction and output folder
qaraqalpaq --to cyrillic -i Hisobot.docx --keep-names
```

**In Python:**

```python
from qaraqalpaq.files import convert_path
for r in convert_path("Ҳүжжетлер", "Hujjetler_latin", mode="latin"):
    print(r.status, r.source, r.target)
```

| Format | What is converted |
|---|---|
| .docx | body text, tables, headers, footers, footnotes, comments |
| .xlsx | cell text (numbers and formulas are left alone) |
| .pptx | slides and speaker notes |
| .txt .md .csv .tsv .srt .vtt | all text (UTF-8, UTF-16 or old Windows-1251 Cyrillic) |
| .html .htm | visible text only, tags and scripts untouched |

Links and e-mail addresses are never converted. Other file types (images, PDF, …) are skipped and listed.
Folder names and Cyrillic file names are converted to Latin (`Ҳисобот.docx → Hisobot.docx`), unless you choose `--keep-names`.

## JavaScript

```html
<script src="qaraqalpaq.js"></script>
<script>
  Qaraqalpaq.toLatin("Нөкис");        // "Nókis"
  Qaraqalpaq.toCyrillic("Nókis");     // "Нөкис"
  Qaraqalpaq.normalizeLatin("jan'a"); // "jańa"
</script>
```

```js
const Q = require("./js/qaraqalpaq.js"); // Node

// whole files (browser or Node 18+), no dependencies
const F = require("./js/qaraqalpaq-files.js");
const { data, fn } = await F.convertBytes(bytes, "Ҳисобот.docx", "auto");
```

## Keyboard layouts

| | How to install |
|---|---|
| **macOS** | Copy `keyboards/macos/Qaraqalpaq.keylayout` to `~/Library/Keyboard Layouts/`, log out and in, then add *Qaraqalpaq Latin (2016)* in System Settings → Keyboard → Input Sources (category *Others*). Type with **Option**. |
| **Windows (no install)** | Install [AutoHotkey v2](https://www.autohotkey.com/) and run `keyboards/windows/qaraqalpaq.ahk`. Type with **Right Alt**. |
| **Windows (real layout)** | Open `keyboards/windows/kaalat16.klc` in [Microsoft Keyboard Layout Creator 1.4](https://www.microsoft.com/download/details.aspx?id=102134), *Project → Build DLL and Setup Package*, run the generated `setup.exe`. Type with **AltGr** (Right Alt). |

| Key | + AltGr / Option | + Shift |
|:-:|:-:|:-:|
| A | á | Á |
| G | ǵ | Ǵ |
| I | ı | Í |
| N | ń | Ń |
| O | ó | Ó |
| U | ú | Ú |

All layouts are generated from one table: `python keyboards/build.py`.

## Alphabet table

| Cyrillic | Latin | Cyrillic | Latin | Cyrillic | Latin |
|---|---|---|---|---|---|
| А а | A a | Қ қ | Q q | Ў ў | W w |
| Ә ә | Á á | Л л | L l | Ф ф | F f |
| Б б | B b | М м | M m | Х х | X x |
| В в | V v | Н н | N n | Ҳ ҳ | H h |
| Г г | G g | Ң ң | Ń ń | Ц ц | C c |
| Ғ ғ | Ǵ ǵ | О о | O o | Ч ч | Ch ch |
| Д д | D d | Ө ө | Ó ó | Ш ш | Sh sh |
| Е е | E e | П п | P p | Щ щ | Sh sh |
| Ё ё | Yo yo | Р р | R r | Ъ ъ | — |
| Ж ж | J j | С с | S s | Ы ы | Í ı |
| З з | Z z | Т т | T t | Ь ь | — |
| И и | I i | У у | U u | Э э | E e |
| Й й | Y y | Ү ү | Ú ú | Ю ю | Yu yu |
| К к | K k | | | Я я | Ya ya |

## Known limitations

- **Ъ, Ь, Щ are lost** going to Latin (`компьютер → kompyuter → компютер`). This follows the official alphabet, which has no letters for them.
- **Э vs Е**: Latin `e` becomes `е`, except for a list of common loanwords (`ekonomika`, `elektr`, `energiya`, …) that become `э`. More words are welcome as pull requests.
- `sh` is always read as **Ш**. The rare `s + h` joint inside a word is not detected.
- In Word files a word split between two differently formatted pieces (e.g. half bold) is converted piece by piece; in rare cases the capital letters of `Sh`/`Ch` may come out differently.
- Text inside images, PDF files and text boxes drawn as shapes in Excel is not converted.
- The old-Latin fix treats an apostrophe after `a g i n o u` as a letter mark, except when it closes a quoted word (`'qala'` stays as is).

## Development

```bash
python -m pytest tests          # Python
node tests/test_js.mjs          # JavaScript (same fixtures)
node tests/test_files_js.mjs    # JavaScript file conversion (same expected results as Python)
```

Test cases live in `tests/fixtures.json`. When you add a rule, add a case there and both versions are checked.

## Contributing

Native speakers' help is the most valuable thing: wrong conversions, loanword lists, UI text in Karakalpak. Open an issue with the input, what you got and what you expected.

## License

MIT
