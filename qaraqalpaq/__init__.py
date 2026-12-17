"""qaraqalpaq — Karakalpak language toolkit: Cyrillic ⇄ Latin, old Latin → 2016 Latin."""

from .core import convert, detect, lower, normalize_latin, to_cyrillic, to_latin, upper

__version__ = "0.1.0"
__all__ = ["convert", "detect", "lower", "normalize_latin", "to_cyrillic", "to_latin", "upper"]
