"""Restore missing Karakalpak letters.

People often type Karakalpak without its special letters:

  * Cyrillic on a Russian keyboard:  каракалпакстан нокис   ->  қарақалпақстан нөкис
  * Latin without accents:           Qaraqalpaqstan Respublikasi, Nokis  ->  ... Respublikası, Nókis

    from qaraqalpaq import restore
    restore("каракалпакстан нокис шымбай")   # 'қарақалпақстан нөкис шымбай'
    restore("Nokis qalasi")                  # 'Nókis qalası'

How it works: a known word is looked up; any other word is restored letter by letter from the
letters around it and the word's vowel harmony. See tools/train_restore.py. Accuracy on held-out
text: about 99% of words.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from .core import lower, normalize_latin, to_cyrillic, to_latin, upper

# mode -> (letters that may stand for something else, fold table "real letter -> typed letter")
MODES = {
    "cyr": ({"а": "аә", "г": "гғ", "к": "кқ", "н": "нң", "о": "оө", "у": "уүў", "х": "хҳ"},
            str.maketrans("әғқңөүўҳ", "агкноуух")),
    "lat": ({"а": "аә", "г": "гғ", "и": "иы", "н": "нң", "о": "оө", "у": "уү"},
            str.maketrans("әғңөүы", "агноуи")),
}
LEVELS = [(4, 3), (3, 3), (3, 2), (2, 2), (2, 1), (1, 1), (1, 0), (0, 0)]
BACK, FRONT = set("аоуыёюя"), set("әөүеиэ")

CYR_SPECIAL = set("әғқңөүўҳӘҒҚҢӨҮЎҲ")
LAT_SPECIAL = set("áǵıńóúÁǴÍŃÓÚ")
_CYR_WORD = re.compile(r"^[а-яёәғқңөүўҳ]+$")
_TOKEN = re.compile(r"https?://\S+|www\.\S+|[\w.+-]+@[\w-]+\.[\w.-]+|[\u0400-\u04FF]+|[A-Za-zÁáǴǵÍıŃńÓóÚú]+")


def _harm(left: str) -> str:
    for ch in reversed(left):
        if ch in BACK:
            return "b"
        if ch in FRONT:
            return "f"
    return "n"


class Restorer:
    def __init__(self, data: dict):
        self.modes = data["modes"]

    # -- folded / lower-case Cyrillic words ---------------------------------
    def _walk(self, word: str, mode: str) -> str:
        extra, fold = MODES[mode]
        table = self.modes[mode]["table"]
        right_all = word.translate(fold) + "$"
        out = "^"
        for i, ch in enumerate(word):
            if ch in extra:
                right = right_all[i + 1:]
                h = _harm(out)
                pick = ch
                for l, r in LEVELS:
                    k = f"{h}{out[max(0, len(out) - l):] if l else ''}[{ch}]{right[:r]}"
                    if k in table:
                        pick = table[k]
                        break
                else:
                    pick = table.get(f"[{ch}]", ch)
                out += pick
            else:
                out += ch
        return out[1:]

    @staticmethod
    def _fits(typed: str, cand: str, mode: str) -> bool:
        extra = MODES[mode][0]
        return len(typed) == len(cand) and all(c == t or c in extra.get(t, "") for t, c in zip(typed, cand))

    def restore_folded(self, word: str, mode: str, prev: str | None = None, nxt: str | None = None) -> str:
        m = self.modes[mode]
        key = word.translate(MODES[mode][1])
        for hint in (f"p {prev} {key}" if prev else None, f"n {key} {nxt}" if nxt else None):
            if hint:
                w = m["context"].get(hint)
                if w and self._fits(word, w, mode):
                    return w
        w = m["exceptions"].get(key)
        if w and self._fits(word, w, mode):
            return w
        return self._walk(word, mode)

    def restore_folded_words(self, words: list, mode: str) -> list:
        fold = MODES[mode][1]
        keys = [w.translate(fold) for w in words]
        return [self.restore_folded(w, mode, keys[i - 1] if i else None, keys[i + 1] if i + 1 < len(words) else None)
                for i, w in enumerate(words)]

    # -- real text -----------------------------------------------------------
    def restore(self, text: str, cyrillic: bool = True, latin: bool = True) -> str:
        """Restore letters in Cyrillic and/or Latin words; everything else is kept as is."""
        if latin:
            text = normalize_latin(text)
        tokens = list(_TOKEN.finditer(text))
        jobs = []  # (match, mode, cyrillic lower-case word)
        for m in tokens:
            t = m.group(0)
            if "/" in t or "@" in t or t.startswith("www."):
                continue
            if "\u0400" <= t[0] <= "\u04ff":
                if cyrillic:
                    w = t.lower().replace("һ", "ҳ")
                    if _CYR_WORD.match(w):
                        jobs.append((m, "cyr", w))
            elif latin:
                w = to_cyrillic(lower(t)).lower()
                if _CYR_WORD.match(w):
                    jobs.append((m, "lat", w))
        out, last = [], 0
        for i, (m, mode, w) in enumerate(jobs):
            prev = jobs[i - 1][2].translate(MODES[jobs[i - 1][1]][1]) if i and jobs[i - 1][1] == mode else None
            nxt = jobs[i + 1][2].translate(MODES[jobs[i + 1][1]][1]) if i + 1 < len(jobs) and jobs[i + 1][1] == mode else None
            r = self.restore_folded(w, mode, prev, nxt)
            src = m.group(0)
            new = r if mode == "cyr" else to_latin(r)
            out.append(text[last:m.start()])
            out.append(_copy_case(src, new))
            last = m.end()
        out.append(text[last:])
        return "".join(out)


def _copy_case(src: str, new: str) -> str:
    if len(src) == len(new):
        return "".join(upper(n) if s != lower(s) else n for s, n in zip(src, new))
    if src == upper(src) and len(src) > 1:
        return upper(new)
    if src[0] != lower(src[0]):
        return upper(new[0]) + new[1:]
    return new


@lru_cache(maxsize=1)
def _default() -> Restorer:
    path = Path(__file__).parent / "data" / "restore.json"
    return Restorer(json.loads(path.read_text(encoding="utf-8")))


def needs_restore(text: str) -> dict:
    """Which scripts in the text look typed without Karakalpak letters."""
    has_cyr = bool(re.search(r"[\u0400-\u04FF]", text))
    has_lat = bool(re.search(r"[A-Za-z]", text))
    return {
        "cyrillic": has_cyr and not any(ch in CYR_SPECIAL for ch in text),
        "latin": has_lat and not any(ch in LAT_SPECIAL for ch in normalize_latin(text)),
    }


def restore(text: str, mode: str = "auto") -> str:
    """Put back missing Karakalpak letters.

    mode="auto": only touch a script that has none of its special letters in the whole text
                 (text written with a proper keyboard is left alone).
    mode="on":   restore every word.
    """
    if mode == "auto":
        need = needs_restore(text)
        if not need["cyrillic"] and not need["latin"]:
            return text
        return _default().restore(text, cyrillic=need["cyrillic"], latin=need["latin"])
    return _default().restore(text)


def fixer(sample: str, mode: str = "auto"):
    """Return a function that restores letters, decided once for a whole document.

    mode: "auto" (decide from `sample`), "on" (always) or "off" (never)."""
    if mode == "off":
        return lambda t: t
    if mode == "on":
        return lambda t: _default().restore(t)
    need = needs_restore(sample)
    if not need["cyrillic"] and not need["latin"]:
        return lambda t: t
    return lambda t: _default().restore(t, cyrillic=need["cyrillic"], latin=need["latin"])
