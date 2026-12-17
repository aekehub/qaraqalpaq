"""qaraqalpaq — Karakalpak language toolkit: Cyrillic ⇄ Latin, old Latin → 2016 Latin,
restoring letters typed on a Russian keyboard or without accents."""

from .core import convert, detect, lower, normalize_latin, to_cyrillic, to_latin, upper
from .restore import needs_restore, restore

__version__ = "0.1.0"
__all__ = ["convert", "detect", "lower", "needs_restore", "normalize_latin", "restore", "to_cyrillic", "to_latin", "upper"]
