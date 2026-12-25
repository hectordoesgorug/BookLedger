"""Deterministic, theme-aware colors for free-form genre labels."""

from __future__ import annotations

import colorsys
import hashlib

_GENRE_HUES = {
    "science": 188,
    "social science": 218,
    "politics": 252,
    "fiction": 326,
    "medical": 4,
    "history": 38,
    "art": 20,
    "biography": 112,
    "humor": 56,
    "religion/new age": 278,
    "children": 166,
    "general knowledge": 202,
    "miscellaneous": 236,
}


def genre_label_colors(genre: str, theme: str) -> tuple[str, str]:
    """Return readable background and foreground colors for a genre label."""
    normalized = str(genre or "").strip().casefold()
    digest = hashlib.sha256(normalized.encode("utf-8")).digest()
    fallback_hue = (int.from_bytes(digest[:2], "big") / 65536 * 360 + 67) % 360
    hue = _GENRE_HUES.get(normalized, fallback_hue) / 360
    dark = theme == "bootstrap-dark"
    background = colorsys.hls_to_rgb(hue, 0.30 if dark else 0.90, 0.58)
    foreground = colorsys.hls_to_rgb(hue, 0.88 if dark else 0.20, 0.72)

    def hex_color(rgb: tuple[float, float, float]) -> str:
        return "#" + "".join(f"{round(channel * 255):02x}" for channel in rgb)

    return hex_color(background), hex_color(foreground)
