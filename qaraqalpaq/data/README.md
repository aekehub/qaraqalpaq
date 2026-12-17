# restore.json

Data for restoring missing Karakalpak letters (`qaraqalpaq/restore.py`, `js/qaraqalpaq-restore.js`).

Built by `tools/train_restore.py` from the articles of the
[Karakalpak Wikipedia](https://kaa.wikipedia.org/) (dump of 1 December 2026),
whose text is available under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
This file is a derived work and is shared under the same license, CC BY-SA 4.0.
The code of the project is MIT.

Contents, for each input kind (`cyr`: Cyrillic from a Russian keyboard, `lat`: Latin without accents):

- `table` — letter choices by surrounding letters and vowel harmony
- `exceptions` — known words the table would get wrong
- `context` — hints from the neighbouring word for ambiguous words (ен/ең, көл/қол)

Held-out accuracy (10% of articles not used for training): 99.1% of words (`cyr`), 99.4% (`lat`).
