"""Karakalpak (Qaraqalpaq) script conversion.

Supported scripts:
  * Cyrillic                      — Қарақалпақ тили
  * Latin 2016 (current, acutes)  — Qaraqalpaq tili, Ájiniyaz, ǵ, ń, ı
  * Latin 2009 (apostrophes)      — A'jiniyaz, g', n', i' ...  (input only)
"""

from __future__ import annotations

import re
import unicodedata

__all__ = [
    "to_latin",
    "to_cyrillic",
    "normalize_latin",
    "detect",
    "convert",
    "upper",
    "lower",
]

# ---------------------------------------------------------------------------
# Cyrillic -> Latin 2016
# ---------------------------------------------------------------------------

CYR_TO_LAT = {
    "а": "a", "ә": "á", "б": "b", "в": "v", "г": "g", "ғ": "ǵ", "д": "d",
    "е": "e", "ё": "yo", "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k",
    "қ": "q", "л": "l", "м": "m", "н": "n", "ң": "ń", "о": "o", "ө": "ó",
    "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ү": "ú", "ў": "w",
    "ф": "f", "х": "x", "ҳ": "h", "һ": "h", "ц": "c", "ч": "ch", "ш": "sh",
    "щ": "sh", "ъ": "", "ы": "ı", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}

# Special case pairs: Python's str.upper()/lower() get ı/Í wrong for Karakalpak.
_UPPER_SPECIAL = {"ı": "Í", "i": "I"}
_LOWER_SPECIAL = {"Í": "ı", "I": "i", "İ": "i"}


def upper(text: str) -> str:
    """Karakalpak-aware upper(): 'ı' -> 'Í' (not 'I')."""
    return "".join(_UPPER_SPECIAL.get(ch, ch.upper()) for ch in text)


def lower(text: str) -> str:
    """Karakalpak-aware lower(): 'Í' -> 'ı' (not 'í')."""
    return "".join(_LOWER_SPECIAL.get(ch, ch.lower()) for ch in text)


def _is_upper_letter(ch: str) -> bool:
    return ch.isalpha() and ch != lower(ch)


def _is_lower_letter(ch: str) -> bool:
    return ch.isalpha() and ch != upper(ch)


def to_latin(text: str) -> str:
    """Convert Karakalpak Cyrillic text to the 2016 Latin alphabet."""
    text = unicodedata.normalize("NFC", text)
    out = []
    n = len(text)
    for i, ch in enumerate(text):
        low = ch.lower()
        if low not in CYR_TO_LAT:
            out.append(ch)
            continue
        lat = CYR_TO_LAT[low]
        if ch == low or not lat:
            out.append(lat)
            continue
        # Uppercase source letter.
        if len(lat) == 1:
            out.append(upper(lat))
            continue
        # Digraph (Sh, Ch, Yo, Yu, Ya): ALL CAPS if the word around it is caps.
        nxt = text[i + 1] if i + 1 < n else ""
        prv = text[i - 1] if i > 0 else ""
        if _is_upper_letter(nxt) or (_is_upper_letter(prv) and not _is_lower_letter(nxt)):
            out.append(upper(lat))
        else:
            out.append(upper(lat[0]) + lat[1:])
    return "".join(out)


# ---------------------------------------------------------------------------
# Latin 2009 (apostrophes) -> Latin 2016 (acutes)
# ---------------------------------------------------------------------------

APOSTROPHES = "'ʻʼ’‘`´"
_OLD_TO_NEW = {
    "a": "á", "A": "Á",
    "g": "ǵ", "G": "Ǵ",
    "i": "ı", "I": "Í",
    "n": "ń", "N": "Ń",
    "o": "ó", "O": "Ó",
    "u": "ú", "U": "Ú",
}
_OLD_RE = re.compile(r"([AaGgIiNnOoUu])([%s])(?=(\w?))" % re.escape(APOSTROPHES))


def normalize_latin(text: str) -> str:
    """Bring any Karakalpak Latin text to the 2016 standard.

    * a' g' i' n' o' u' (any apostrophe-like character) -> á ǵ ı ń ó ú
    * combining accents are composed (n + U+0301 -> ń)
    * 'í' (a common typo for 'ı') -> 'ı'
    * 'İ' (1995 dotted capital) -> 'I'

    An apostrophe at the very end of a word is only converted if the word
    was not opened with a quote, so  'qala'  stays a quoted word.
    """
    text = unicodedata.normalize("NFC", text)

    def repl(m: re.Match) -> str:
        letter, _apos, following = m.group(1), m.group(2), m.group(3)
        if not following:
            # End of word: if the word was opened with a quote, this is the
            # closing quote, not a letter mark.
            j = m.start()
            while j > 0 and (text[j - 1].isalnum() or text[j - 1] in APOSTROPHES):
                j -= 1
            if text[j] in APOSTROPHES:
                return m.group(0)
        return _OLD_TO_NEW[letter]

    text = _OLD_RE.sub(repl, text)
    text = text.replace("í", "ı").replace("İ", "I")
    return text


# ---------------------------------------------------------------------------
# Latin 2016 -> Cyrillic
# ---------------------------------------------------------------------------

LAT_TO_CYR = {
    "a": "а", "á": "ә", "b": "б", "c": "ц", "d": "д", "e": "е", "f": "ф",
    "g": "г", "ǵ": "ғ", "h": "ҳ", "x": "х", "ı": "ы", "i": "и", "j": "ж",
    "k": "к", "q": "қ", "l": "л", "m": "м", "n": "н", "ń": "ң", "o": "о",
    "ó": "ө", "p": "п", "r": "р", "s": "с", "t": "т", "u": "у", "ú": "ү",
    "v": "в", "w": "ў", "y": "й", "z": "з",
}
LAT_DIGRAPHS = {"sh": "ш", "ch": "ч", "yo": "ё", "yu": "ю", "ya": "я"}

# Loanwords (mostly from Russian) that start with Э in Cyrillic.
E_LOAN_PREFIXES = (
    "ekonom", "elektr", "eksport", "eksper", "ekran", "ekzam",
    "energ", "evolyuc", "effekt", "emocion", "etaj", "etap", "ekolog",
    "epizod", "epox", "estrad", "estet", "etika", "etnik", "evakuac",
)


def _word_starts_with_loan_e(text: str, i: int) -> bool:
    if i > 0 and text[i - 1].isalpha():
        return False
    rest = lower(text[i : i + 12])
    return any(rest.startswith(p) for p in E_LOAN_PREFIXES)


_LINK_RE = re.compile(r"(https?://\S+|www\.\S+|[\w.+-]+@[\w-]+\.[\w.-]+)")


def to_cyrillic(text: str) -> str:
    """Convert Karakalpak Latin text (2016, or 2009 apostrophes) to Cyrillic.

    Links and e-mail addresses are left as they are."""
    parts = _LINK_RE.split(text)
    if len(parts) > 1:
        return "".join(p if i % 2 else _to_cyrillic(p) for i, p in enumerate(parts))
    return _to_cyrillic(text)


def _to_cyrillic(text: str) -> str:
    text = normalize_latin(text)
    out = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        pair = lower(text[i : i + 2])
        if len(pair) == 2 and pair in LAT_DIGRAPHS:
            cyr = LAT_DIGRAPHS[pair]
            out.append(cyr.upper() if _is_upper_letter(ch) else cyr)
            i += 2
            continue
        low = lower(ch)
        if low in LAT_TO_CYR:
            cyr = LAT_TO_CYR[low]
            if low == "e" and _word_starts_with_loan_e(text, i):
                cyr = "э"
            out.append(cyr.upper() if _is_upper_letter(ch) else cyr)
        else:
            out.append(ch)
        i += 1
    return "".join(out)


# ---------------------------------------------------------------------------
# Detection / convenience
# ---------------------------------------------------------------------------

_CYR_RE = re.compile(r"[\u0400-\u04FF]")
_LAT_RE = re.compile(r"[A-Za-zÁáǴǵÍıŃńÓóÚú]")


def detect(text: str) -> str | None:
    """Return 'cyrillic', 'latin' or None (no letters). Links and e-mails are not counted."""
    text = _LINK_RE.sub(" ", text)
    c = len(_CYR_RE.findall(text))
    l = len(_LAT_RE.findall(text))
    if c == 0 and l == 0:
        return None
    return "cyrillic" if c >= l else "latin"


def convert(text: str) -> str:
    """Auto-detect the script and convert to the other one."""
    return to_latin(text) if detect(text) == "cyrillic" else to_cyrillic(text)
