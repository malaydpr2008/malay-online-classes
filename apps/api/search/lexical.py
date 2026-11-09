"""Word matching with typo tolerance (slice 010, research R3).

A query becomes an OR of its words (the last one as a prefix, as people type) in each language's
text search configuration. Words of 4+ characters that no indexed text contains are expanded with up
to two lexicon words that look alike (trigram similarity). Ranks weigh title A 1.0 > summary B 0.4 >
body C 0.2 > transcript D 0.1, and a corrected word counts 0.7 of an exact one. An item matching
more words ranks higher; the engine then fuses this list with meaning matches (R6).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from django.conf import settings
from django.db import connection, transaction

from .documents import tokens
from .models import SearchTerm

MAX_WORDS = 10
MIN_TYPO_LENGTH = 4
CORRECTIONS_PER_WORD = 2
CORRECTION_WEIGHT = 0.7
RANK_WEIGHTS = "{0.1, 0.2, 0.4, 1.0}"  # D, C, B, A
# Hindi function words: Postgres has no Hindi stop list, and "का" alone would match half the
# library. Dropped from a query unless nothing else is left (`english` drops the English ones).
HINDI_STOP = frozenset(
    {
        "का",
        "की",
        "के",
        "को",
        "में",
        "से",
        "पर",
        "है",
        "हैं",
        "था",
        "थी",
        "थे",
        "और",
        "या",
        "भी",
        "ही",
        "तो",
        "ने",
        "कि",
        "एक",
        "यह",
        "वह",
        "इस",
        "उस",
        "क्या",
        "कैसे",
        "क्यों",
        "कौन",
        "कब",
        "लिए",
        "साथ",
        "बिना",
        "होता",
        "होती",
        "होते",
        "हो",
    }
)


@dataclass
class ParsedQuery:
    words: list[str] = field(default_factory=list)
    corrections: dict[str, list[str]] = field(default_factory=dict)

    @property
    def empty(self) -> bool:
        return not self.words

    def exact(self) -> str:
        """`a | b | c:*` as tsquery text (words are letters, marks and digits: no quoting)."""
        if not self.words:
            return ""
        return " | ".join([*self.words[:-1], f"{self.words[-1]}:*"])

    def corrected(self) -> str:
        return " | ".join(w for fixes in self.corrections.values() for w in fixes)


def normalise(text: str) -> str:
    return text.strip()[: int(settings.SEARCH["MAX_QUERY_CHARS"])]


def max_edits(word: str) -> int:
    """Typos allowed: 1 up to 5 letters, 2 up to 9, then 3."""
    return 1 if len(word) <= 5 else 2 if len(word) <= 9 else 3


def edit_distance(a: str, b: str, limit: int) -> int:
    """Damerau-Levenshtein (optimal string alignment): a swap of two letters is one edit.
    Returns `limit + 1` as soon as the distance must exceed `limit`."""
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    previous2: list[int] = []
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cost = ca != cb
            current[j] = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
            if i > 1 and j > 1 and ca == b[j - 2] and a[i - 2] == cb:
                current[j] = min(current[j], previous2[j - 2] + 1)
        if min(current) > limit:
            return limit + 1
        previous2, previous = previous, current
    return previous[-1]


def corrections(word: str) -> list[str]:
    """Lexicon words within the allowed edits, nearest first (research R3).

    Candidates come from two indexed lookups: trigram look-alikes (most typos) and words with the
    same first letter and a similar length (swapped letters share few trigrams: "pyhton"/"python"
    0.27). The edit distance decides. Tokens hold letters, marks and digits only: no LIKE escaping.
    """
    limit = max_edits(word)
    threshold = float(settings.SEARCH["TYPO_MIN_SIMILARITY"])
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute(
            "SELECT set_config('pg_trgm.similarity_threshold', %s, true)", [str(threshold)]
        )
        cursor.execute(
            """
            (SELECT word FROM search_searchterm WHERE word %% %s LIMIT 100)
            UNION
            (SELECT word FROM search_searchterm
             WHERE word LIKE %s AND length(word) BETWEEN %s AND %s LIMIT 200)
            """,
            [
                word,
                word[0] + "%",
                len(word) - limit,
                len(word) + limit,
            ],
        )
        candidates = {row[0] for row in cursor.fetchall()} - {word}
    scored = sorted(
        (distance, candidate)
        for candidate in candidates
        if (distance := edit_distance(word, candidate, limit)) <= limit
    )
    return [candidate for _, candidate in scored[:CORRECTIONS_PER_WORD]]


def parse(text: str) -> ParsedQuery:
    """Words of the query (at most 10) and look-alike lexicon words for the unknown ones."""
    found = [w for w in tokens(normalise(text)) if w][:MAX_WORDS]
    meaningful = [w for w in found if w not in HINDI_STOP]
    query = ParsedQuery(words=list(dict.fromkeys(meaningful or found)))
    candidates = [w for w in query.words if len(w) >= MIN_TYPO_LENGTH and not w.isdigit()]
    if not candidates:
        return query
    known = set(SearchTerm.objects.filter(word__in=candidates).values_list("word", flat=True))
    # the last word may be unfinished: a prefix of a known word is not a typo
    unknown = [w for w in candidates if w not in known]
    if (
        unknown
        and unknown[-1] == query.words[-1]
        and SearchTerm.objects.filter(word__startswith=unknown[-1]).exists()
    ):
        unknown = unknown[:-1]
    for word in unknown:
        fixes = corrections(word)
        if fixes:
            query.corrections[word] = fixes
    return query


def ranked(
    query: ParsedQuery,
    kinds: list[str],
    *,
    restrict: dict[str, list[UUID]] | None = None,
    limit: int | None = None,
) -> dict[str, list[UUID]]:
    """kind → item keys, best first (at most `limit` per kind; any language version can match)."""
    out: dict[str, list[UUID]] = {kind: [] for kind in kinds}
    if query.empty or not kinds:
        return out
    limit = limit or int(settings.SEARCH["CANDIDATES"])
    params: dict[str, Any] = {
        "exact": query.exact(),
        "fixed": query.corrected(),
        "kinds": kinds,
        "weights": RANK_WEIGHTS,
        "fix_weight": CORRECTION_WEIGHT,
        "limit": limit,
    }
    restrict_sql = ""
    if restrict is not None:
        clauses = []
        for n, kind in enumerate(kinds):
            params[f"rk{n}"] = kind
            params[f"rkeys{n}"] = [str(k) for k in restrict.get(kind, [])]
            clauses.append(f"(d.kind = %(rk{n})s AND d.key = ANY(%(rkeys{n})s::uuid[]))")
        restrict_sql = "AND (" + " OR ".join(clauses) + ")"
    # only fixed fragments are interpolated (restrict_sql names parameters); values are parameters
    sql = f"""
        WITH q AS (
            SELECT to_tsquery('english', %(exact)s) AS e_en,
                   to_tsquery('simple', %(exact)s) AS e_si,
                   to_tsquery('english', %(fixed)s) AS f_en,
                   to_tsquery('simple', %(fixed)s) AS f_si
        ),
        hits AS (
            SELECT d.kind, d.key,
                   max(CASE WHEN d.locale = 'en'
                       THEN ts_rank_cd(%(weights)s::float4[], d.vector, q.e_en)
                            + %(fix_weight)s * ts_rank_cd(%(weights)s::float4[], d.vector, q.f_en)
                       ELSE ts_rank_cd(%(weights)s::float4[], d.vector, q.e_si)
                            + %(fix_weight)s * ts_rank_cd(%(weights)s::float4[], d.vector, q.f_si)
                   END) AS rank
            FROM search_searchdocument d, q
            WHERE d.kind = ANY(%(kinds)s)
              AND ((d.locale = 'en' AND d.vector @@ (q.e_en || q.f_en))
                OR (d.locale <> 'en' AND d.vector @@ (q.e_si || q.f_si)))
              {restrict_sql}
            GROUP BY d.kind, d.key
        )
        SELECT kind, key FROM (
            SELECT kind, key, rank,
                   row_number() OVER (PARTITION BY kind ORDER BY rank DESC, key) AS n
            FROM hits
        ) ranked
        WHERE n <= %(limit)s
        ORDER BY kind, n
    """  # noqa: S608
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        for kind, key in cursor.fetchall():
            out[kind].append(key if isinstance(key, UUID) else UUID(str(key)))
    return out
