"""The workspace's colours: the site's navy and amber (apps/web/src/styles/tokens.css).

Kept here as data so `tests/test_branding.py` can prove AA contrast for every text/background pair
and that `static/workspace/workspace.css` uses exactly these values.
"""

from __future__ import annotations

NAVY = "#0b1b3f"  # --moc-primary (light): the side menu
ACTION = "#1d3a8a"  # buttons and links on light surfaces (the navy family, a readable link)
AMBER = "#f59e0b"  # --moc-accent: marks only (never text on white)
ON_AMBER = "#0b1b3f"  # --moc-on-accent
LINK_DARK = "#a5b8f0"  # --moc-primary (dark): links on dark surfaces
WHITE = "#ffffff"
DARK_SURFACE = "#262626"  # Wagtail's dark page surface (grey-600)

# (text, background, what it is): each must reach 4.5:1
PAIRS = [
    (WHITE, NAVY, "menu labels on the side menu"),
    (WHITE, ACTION, "button labels"),
    (ACTION, WHITE, "links on light surfaces"),
    (NAVY, WHITE, "headings and labels on light surfaces"),
    (ON_AMBER, AMBER, "text on an amber mark"),
    (LINK_DARK, DARK_SURFACE, "links on dark surfaces"),
    (AMBER, NAVY, "the amber marker on the side menu"),
]


def _channel(value: int) -> float:
    part = value / 255
    return part / 12.92 if part <= 0.03928 else ((part + 0.055) / 1.055) ** 2.4


def luminance(colour: str) -> float:
    red, green, blue = (int(colour[i : i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * _channel(red) + 0.7152 * _channel(green) + 0.0722 * _channel(blue)


def contrast(first: str, second: str) -> float:
    """WCAG 2 contrast ratio (the same formula as the website's tokens-contrast test)."""
    lighter, darker = sorted((luminance(first), luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)
