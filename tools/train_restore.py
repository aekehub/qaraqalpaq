"""Train the letter-restoration data (qaraqalpaq/data/restore.json) from Karakalpak Wikipedia.

    python tools/train_restore.py                 # downloads the dump (~32 MB) and trains
    python tools/train_restore.py --dump file.bz2 # use a dump you already have

What it learns, for two kinds of input:
  cyr - Cyrillic typed on a Russian keyboard:  к г н о у а х  instead of  қ ғ ң ө ү/ў ә ҳ
  lat - Latin typed without accents:           a g i n o u    instead of  á ǵ ı ń ó ú

1. table      - which letter to choose, from the letters around it (left: already restored,
                right: as typed) and the word's vowel harmony. Stored only where it changes
                the answer of a shorter context, so it stays small.
2. exceptions - known words that the table would get wrong.
3. context    - for words that are ambiguous even when known (ен/ең, көл/қол), hints from the
                previous or next word.

Training text: Karakalpak Wikipedia, CC BY-SA 4.0. 90% of articles train, 10% are held out to
measure accuracy.
"""

import argparse
import bz2
import collections
import json
import random
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qaraqalpaq import normalize_latin, to_cyrillic  # noqa: E402
from qaraqalpaq.restore import BACK, FRONT, LEVELS, MODES, Restorer  # noqa: E402

DUMP_URL = "https://dumps.wikimedia.org/kaawiki/latest/kaawiki-latest-pages-articles.xml.bz2"
TOK = re.compile(r"[A-Za-zÁáǴǵÍıŃńÓóÚúʻ'’]+|[\u0400-\u04FF]+")
OK = re.compile(r"^[абвгғдеёжзийкқлмнңоөпрстуүўфхҳцчшщъыьэюяә]+$")


def clean(t: str) -> str:
    t = re.sub(r"<!--.*?-->", " ", t, flags=re.S)
    t = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", " ", t, flags=re.S)
    for _ in range(3):
        t = re.sub(r"\{\{[^{}]*\}\}", " ", t)
    t = re.sub(r"\{\|.*?\|\}", " ", t, flags=re.S)
    t = re.sub(r"\[\[(?:Fayl|File|Súwret|Image|Kategoriya|Category|Файл|Сурет)[^\]]*\]\]", " ", t, flags=re.I)
    t = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"\[https?://\S+\s*([^\]]*)\]", r"\1", t)
    t = re.sub(r"https?://\S+", " ", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"'{2,}|={2,}|&\w+;", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def articles(dump: Path):
    with bz2.open(dump, "rb") as f:
        for _, el in ET.iterparse(f):
            if el.tag.rsplit("}", 1)[-1] == "page":
                ns, txt = el.find("./{*}ns"), el.find(".//{*}text")
                if ns is not None and ns.text == "0" and txt is not None and txt.text:
                    low = txt.text.lower()
                    if not low.startswith("#redirect") and not low.startswith("#qayta"):
                        c = clean(txt.text)
                        if len(c) > 200:
                            yield c
                el.clear()


_cache: dict = {}


def cyr_word(w: str) -> str:
    r = _cache.get(w)
    if r is None:
        if re.match(r"[\u0400-\u04FF]", w):
            r = w.lower().replace("һ", "ҳ")
        else:
            r = to_cyrillic(normalize_latin(w).strip("'’ʻ")).lower()
        r = r if OK.match(r) else ""
        _cache[w] = r
    return r


def harm(left: str) -> str:
    for ch in reversed(left):
        if ch in BACK:
            return "b"
        if ch in FRONT:
            return "f"
    return "n"


def ctx_keys(left: str, ch: str, right: str):
    h = harm(left)
    return [f"{h}{left[max(0, len(left) - l):] if l else ''}[{ch}]{right[:r]}" for l, r in LEVELS] + [f"[{ch}]"]


def train_table(words, extra, fold):
    counts = collections.defaultdict(collections.Counter)
    for w in words:  # one vote per distinct word: generalises better to unseen words
        f = w.translate(fold)
        lw, rf = "^" + w, f + "$"
        for i, ch in enumerate(f):
            if ch in extra:
                for k in ctx_keys(lw[: i + 1], ch, rf[i + 1:]):
                    counts[k][w[i]] += 1
    table: dict = {}

    def parents(k):
        if k.startswith("["):
            return []
        h = k[0]
        i = k.index("[")
        left, ch, right = k[1:i], k[i + 1], k[i + 3:]
        out = [f"{h}{left[max(0, len(left) - l):] if l else ''}[{ch}]{right[:r]}"
               for l, r in LEVELS if l <= len(left) and r <= len(right) and (l, r) != (len(left), len(right))]
        return [x for x in out if len(x) < len(k)] + [f"[{ch}]"]

    for k in sorted(counts, key=len):  # nested contexts: shorter key = less specific
        cnt = counts[k]
        if sum(cnt.values()) < 2 and not k.startswith("["):
            continue
        best = cnt.most_common(1)[0][0]
        pred = next((table[p] for p in parents(k) if p in table), None)
        if pred != best:
            table[k] = best
    return table


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", type=Path, help="kaawiki-*-pages-articles.xml.bz2 (downloaded if missing)")
    ap.add_argument("--out", type=Path, default=ROOT / "qaraqalpaq" / "data" / "restore.json")
    a = ap.parse_args()

    dump = a.dump or Path("kaawiki-latest-pages-articles.xml.bz2")
    if not dump.exists():
        print("downloading", DUMP_URL)
        urllib.request.urlretrieve(DUMP_URL, dump)

    arts = list(articles(dump))
    random.seed(7)
    random.shuffle(arts)
    cut = int(len(arts) * 0.9)
    seqs, test = [], []
    df = collections.Counter()
    for i, art in enumerate(arts):
        ws = [w for w in (cyr_word(t) for t in TOK.findall(art)) if w]
        if i < cut:
            seqs.append(ws)
            df.update(set(ws))
        elif len(test) < 1500:
            test.append(ws)
    print(f"articles: {len(arts)}  train words: {len(df)}")

    data = {"version": 1, "source": "Karakalpak Wikipedia (CC BY-SA 4.0)", "modes": {}}
    for name, (extra, fold) in MODES.items():
        table = train_table(df.keys(), extra, fold)
        best = {}
        for w, c in df.items():
            if c >= 2:
                k = w.translate(fold)
                if k not in best or c > df[best[k]]:
                    best[k] = w
        r = Restorer({"modes": {name: {"table": table, "exceptions": {}, "context": {}}}})
        exceptions = {k: w for k, w in best.items() if r.restore_folded(k, name) != w}
        r = Restorer({"modes": {name: {"table": table, "exceptions": exceptions, "context": {}}}})
        # neighbour hints for words that stay ambiguous
        forms = collections.defaultdict(collections.Counter)
        for w, c in df.items():
            if c >= 2:
                forms[w.translate(fold)][w] += c
        amb = {k for k, cnt in forms.items() if len(cnt) > 1 and sum(cnt.values()) >= 10
               and sorted(cnt.values())[-2] >= 0.03 * sum(cnt.values())}
        pc = collections.defaultdict(collections.Counter)
        for s in seqs:
            fs = [w.translate(fold) for w in s]
            for i, (w, f) in enumerate(zip(s, fs)):
                if f in amb:
                    if i > 0:
                        pc[f"p {fs[i - 1]} {f}"][w] += 1
                    if i + 1 < len(s):
                        pc[f"n {f} {fs[i + 1]}"][w] += 1
        context = {}
        for k, cnt in pc.items():
            f = k.split()[2] if k[0] == "p" else k.split()[1]
            w, c = cnt.most_common(1)[0]
            if c >= 5 and c / sum(cnt.values()) >= 0.75 and w != r.restore_folded(f, name):
                context[k] = w
        data["modes"][name] = {"table": table, "exceptions": exceptions, "context": context}

        # accuracy on held-out articles
        r = Restorer({"modes": {name: data["modes"][name]}})
        ok = tot = 0
        for s in test:
            fs = [w.translate(fold) for w in s]
            got = r.restore_folded_words(fs, name)
            ok += sum(g == w for g, w in zip(got, s))
            tot += len(s)
        print(f"{name}: table {len(table)}, exceptions {len(exceptions)}, context {len(context)}, "
              f"held-out word accuracy {ok / tot:.2%}")

    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    print("written", a.out, f"{a.out.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
