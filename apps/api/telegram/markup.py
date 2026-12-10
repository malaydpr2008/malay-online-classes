"""The editor's rich text → Telegram's own small HTML (slice 021 research R5).

Telegram knows bold, italic, strikethrough, links and quotes, but no paragraphs or lists: those
become line breaks and bullets. Everything is escaped and rebuilt here, so nothing else gets
through. The same result is checked for length, previewed and sent.
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

from django.conf import settings
from wagtail.rich_text import expand_db_html

from cms.richtext import resolve_page_links

SAME = {"b": "b", "strong": "b", "i": "i", "em": "i", "s": "s", "del": "s", "strike": "s"}
BLOCKS = {"p", "li", "blockquote", "h2", "h3", "h4"}


@dataclass(frozen=True)
class Text:
    html: str
    plain: str

    @property
    def length(self) -> int:
        """As Telegram counts: UTF-16 units of the text without its formatting."""
        return len(self.plain.encode("utf-16-le")) // 2


@dataclass
class _Block:
    tag: str
    html: str = ""
    plain: str = ""


def _address(href: str) -> str:
    """A full web address, or nothing: Telegram can't open our relative ones."""
    full = urljoin(f"{settings.SITE_URL}/", href.strip())
    return full if urlsplit(full).scheme in ("http", "https") else ""


class _Converter(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[_Block] = []
        self._open: list[str] = []  # closing tags still to write, innermost last
        self._current: _Block | None = None

    def _block(self) -> _Block:
        if self._current is None:
            self._current = _Block("p")
        return self._current

    def _end(self) -> None:
        if self._current is not None and self._current.plain.strip():
            self.blocks.append(self._current)
        self._current = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in BLOCKS:
            self._end()
            self._current = _Block(tag)
        elif tag == "br":
            block = self._block()
            block.html += "\n"
            block.plain += "\n"
        elif tag in SAME:
            self._block().html += f"<{SAME[tag]}>"
            self._open.append(f"</{SAME[tag]}>")
        elif tag == "a":
            href = _address(dict(attrs).get("href") or "")
            self._block().html += f'<a href="{escape(href)}">' if href else ""
            self._open.append("</a>" if href else "")

    def handle_endtag(self, tag: str) -> None:
        if tag in BLOCKS:
            self._end()
        elif (tag in SAME or tag == "a") and self._open:
            self._block().html += self._open.pop()

    def handle_data(self, data: str) -> None:
        if self._current is None and not data.strip():
            return  # white space between blocks
        block = self._block()
        block.html += escape(data, quote=False)
        block.plain += data

    def result(self) -> Text:
        self._end()
        html = plain = before = ""
        for block in self.blocks:
            gap = "" if not before else "\n" if before == block.tag == "li" else "\n\n"
            bullet = "• " if block.tag == "li" else ""
            body = block.html.strip()
            if block.tag == "blockquote":
                body = f"<blockquote>{body}</blockquote>"
            html += f"{gap}{bullet}{body}"
            plain += f"{gap}{bullet}{block.plain.strip()}"
            before = block.tag
        return Text(html, plain)


def convert(rich_text: str) -> Text:
    converter = _Converter()
    converter.feed(resolve_page_links(expand_db_html(rich_text or ""), "en"))
    converter.close()
    return converter.result()
