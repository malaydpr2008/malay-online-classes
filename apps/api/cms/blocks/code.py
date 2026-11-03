from __future__ import annotations

import re
from typing import Any

from django.core.exceptions import ValidationError
from pygments import lex
from pygments.lexers import get_lexer_by_name
from pygments.token import Token
from wagtail import blocks
from wagtail.blocks import StructBlockValidationError

from .common import LibraryBlock

LANGUAGES = [
    ("text", "Plain text"),
    ("python", "Python"),
    ("javascript", "JavaScript"),
    ("typescript", "TypeScript"),
    ("html", "HTML"),
    ("css", "CSS"),
    ("java", "Java"),
    ("c", "C"),
    ("cpp", "C++"),
    ("csharp", "C#"),
    ("php", "PHP"),
    ("sql", "SQL"),
    ("bash", "Shell"),
    ("json", "JSON"),
    ("yaml", "YAML"),
    ("go", "Go"),
    ("kotlin", "Kotlin"),
    ("swift", "Swift"),
    ("ruby", "Ruby"),
    ("rust", "Rust"),
]
# Pygments token types → short classes the web maps to token colours (research R9)
TOKEN_CLASSES = [
    (Token.Comment, "c"),
    (Token.Keyword, "k"),
    (Token.Literal.String, "s"),
    (Token.Literal.Number, "n"),
    (Token.Operator, "o"),
    (Token.Name.Function, "f"),
    (Token.Name.Class, "t"),
    (Token.Name.Builtin, "t"),
    (Token.Keyword.Type, "t"),
    (Token.Name.Tag, "k"),
    (Token.Name.Attribute, "v"),
    (Token.Name.Variable, "v"),
    (Token.Punctuation, "p"),
]
_RANGE = re.compile(r"^\s*(\d+)\s*(?:-\s*(\d+))?\s*$")
MAX_LINES = 400

TOKEN_SCHEMA = {
    "type": "object",
    "properties": {
        "c": {"type": "string", "description": "Token class: k s c n o f v t p, or empty"},
        "t": {"type": "string"},
    },
    "required": ["c", "t"],
}


def parse_highlight(spec: str, line_count: int) -> list[int]:
    """ "3,5-7" → [3, 5, 6, 7]; raises ValueError for bad input or lines past the end."""
    lines: set[int] = set()
    for part in filter(None, (piece.strip() for piece in (spec or "").split(","))):
        match = _RANGE.match(part)
        if not match:
            raise ValueError(part)
        start = int(match.group(1))
        end = int(match.group(2) or start)
        if start < 1 or end < start or end > line_count:
            raise ValueError(part)
        lines.update(range(start, end + 1))
    return sorted(lines)


def _class(token_type: Any) -> str:
    for parent, short in TOKEN_CLASSES:
        if token_type in parent:
            return short
    return ""


def tokenize(code: str, language: str) -> list[list[dict[str, str]]]:
    """Code → lines of `{c, t}` tokens (adjacent tokens of one class merged)."""
    code = (code or "").replace("\r\n", "\n").rstrip("\n")
    try:
        lexer = get_lexer_by_name(language if language != "text" else "text", stripnl=False)
    except Exception:
        lexer = get_lexer_by_name("text", stripnl=False)
    lines: list[list[dict[str, str]]] = [[]]
    for token_type, text in lex(code, lexer):
        short = _class(token_type)
        for i, piece in enumerate(text.split("\n")):
            if i:
                lines.append([])
            if not piece:
                continue
            line = lines[-1]
            if line and line[-1]["c"] == short:
                line[-1]["t"] += piece
            else:
                line.append({"c": short, "t": piece})
    if len(lines) > 1 and not lines[-1] and not code.endswith("\n"):
        lines.pop()  # Pygments adds a final newline
    return lines[:MAX_LINES]


class CodeBlock(LibraryBlock):
    """#17 Code — highlighted on the server (research R9); an inline script adds a copy button."""

    api_component = "CodeBlock"
    api_fields = {
        "lines": {"type": "array", "items": {"type": "array", "items": TOKEN_SCHEMA}},
        "highlight": {"type": "array", "items": {"type": "integer"}},
    }

    language = blocks.ChoiceBlock(choices=LANGUAGES, default="python")
    filename = blocks.CharBlock(required=False, default="", max_length=120)
    code = blocks.TextBlock(help_text="Paste the code as is (up to 400 lines)")
    highlight_lines = blocks.CharBlock(
        required=False, default="", max_length=100, help_text="Lines to highlight, e.g. 3,5-7"
    )

    class Meta:
        icon = "code"
        label = "Code"

    def clean(self, value: Any) -> Any:
        value = super().clean(value)
        line_count = len((value.get("code") or "").rstrip("\n").split("\n"))
        try:
            parse_highlight(value.get("highlight_lines") or "", line_count)
        except ValueError:
            raise StructBlockValidationError(
                block_errors={
                    "highlight_lines": ValidationError(
                        f"Use line numbers and ranges between 1 and {line_count}, e.g. 3,5-7."
                    )
                }
            ) from None
        return value

    def get_api_representation(self, value: Any, context: Any = None) -> dict[str, Any]:
        data = super().get_api_representation(value, context)
        lines = tokenize(value.get("code") or "", value.get("language") or "text")
        try:
            highlight = parse_highlight(value.get("highlight_lines") or "", len(lines))
        except ValueError:
            highlight = []
        data["lines"] = lines
        data["highlight"] = highlight
        return data
