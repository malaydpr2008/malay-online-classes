"""Catalog filters, facet counts, sorts and paging (FR-018, FR-019, research R5).

Filters run on *English* public courses (structure is synchronised across languages, so Hindi
results are the same set). Within a facet values combine with OR, across facets with AND. A facet's
counts apply every *other* facet's filter. Unknown values and parameters are ignored, never a 400.
Slice 010: `q` narrows every count and result to the search engine's matches (its best 50 courses),
ordered by relevance unless another sort is chosen (FR-014, FR-015).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from django.db.models import Case, Count, F, IntegerField, Q, QuerySet, Value, When

from .models import ContentLanguage, CoursePage, Format, Level
from .public import public_courses, public_subjects

PAGE_SIZE = 24
MAX_PAGE = 100
MAX_THROUGH_PAGE = 10

DURATIONS = {
    "lt1h": Q(total_minutes__lt=60),
    "1to5h": Q(total_minutes__gte=60, total_minutes__lte=300),
    "gt5h": Q(total_minutes__gt=300),
}
SORTS = {
    "recommended": ["-featured", "sort_priority", "-first_published_at", "pk"],
    "newest": ["-first_published_at", "pk"],
    "shortest": ["total_minutes", "title", "pk"],
    "most_watched": [
        "-learners_started",
        "-featured",
        "sort_priority",
        "-first_published_at",
        "pk",
    ],
}
FIELDS = {"format": "format", "level": "level", "language": "content_language"}
CHOICES = {
    "format": [str(value) for value in Format.values],
    "level": [str(value) for value in Level.values],
    "language": [str(value) for value in ContentLanguage.values],
    "duration": list(DURATIONS),
}
FACETS = ["subject", "format", "level", "language", "duration"]
RELEVANCE = "relevance"  # only with a query: the search engine's order
SORT_CHOICES = [RELEVANCE, *SORTS]


@dataclass
class CatalogQuery:
    applied: dict[str, list[str]] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)
    featured: bool = False
    sort: str = "recommended"
    page: int = 1
    through_page: bool = False
    q: str = ""
    _matches: list[UUID] | None = None
    _public_ids: list[int] | None = None

    @property
    def filtered(self) -> bool:
        return any(self.applied.values()) or bool(self.tags) or self.featured or bool(self.q)

    def matches(self) -> list[UUID]:
        """Matching public course keys, best first (searched once per request)."""
        if self._matches is None:
            from search.engine import search

            self._matches = search(self.q, kinds=["course"]).keys("course")
        return self._matches

    def public_ids(self) -> list[int]:
        """The public lead courses' ids, read once per request: results and every facet count
        filter by this list instead of repeating the one-row-per-course query (018d SC-004)."""
        if self._public_ids is None:
            self._public_ids = list(public_courses().values_list("pk", flat=True))
        return self._public_ids


def _ints(value: str | None, default: int, low: int, high: int) -> int:
    try:
        number = int(value or default)
    except ValueError:
        return default
    return min(max(number, low), high)


def parse(params: Any) -> CatalogQuery:
    """Keep only recognised values, in the order given, without duplicates."""
    subjects = set(public_subjects().values_list("slug", flat=True))
    allowed = {"subject": subjects, **{name: set(values) for name, values in CHOICES.items()}}
    applied: dict[str, list[str]] = {}
    for facet in FACETS:
        values = [value for value in params.getlist(facet) if value in allowed[facet]]
        applied[facet] = list(dict.fromkeys(values))
    through = params.get("through_page") in ("1", "true", "True")
    q = (params.get("q") or "").strip()[:200]
    sort = params.get("sort")
    if sort not in SORT_CHOICES:
        sort = RELEVANCE if q else "recommended"  # the default for each kind of view
    if sort == RELEVANCE and not q:
        sort = "recommended"
    return CatalogQuery(
        q=q,
        applied=applied,
        tags=list(dict.fromkeys(params.getlist("tag")))[:10],
        featured=params.get("featured") in ("1", "true", "True"),
        sort=sort,
        page=_ints(params.get("page"), 1, 1, MAX_THROUGH_PAGE if through else MAX_PAGE),
        through_page=through,
    )


def _facet_q(facet: str, values: list[str]) -> Q:
    if not values:
        return Q()
    if facet == "subject":
        return Q(subject__slug__in=values)
    if facet == "duration":
        combined = Q()
        for value in values:
            combined |= DURATIONS[value]
        return combined
    return Q(**{f"{FIELDS[facet]}__in": values})


def _base(query: CatalogQuery) -> QuerySet[CoursePage]:
    queryset = CoursePage.objects.filter(pk__in=query.public_ids()).annotate(
        shown_language=F("locale__language_code")
    )
    if query.tags:
        queryset = queryset.filter(course_tags__tag__slug__in=query.tags).distinct()
    if query.featured:
        queryset = queryset.filter(featured=True)
    if query.q:
        queryset = queryset.filter(translation_key__in=query.matches())
    return queryset


def _ordered(queryset: QuerySet[CoursePage], query: CatalogQuery) -> QuerySet[CoursePage]:
    if query.sort != RELEVANCE:
        return queryset.order_by(*SORTS[query.sort])
    rank = Case(
        *[When(translation_key=key, then=Value(n)) for n, key in enumerate(query.matches())],
        default=Value(len(query.matches())),
        output_field=IntegerField(),
    )
    return queryset.order_by(rank, "pk")


def _filter(queryset: QuerySet[CoursePage], query: CatalogQuery, skip: str | None = None) -> Any:
    for facet in FACETS:
        if facet != skip:
            queryset = queryset.filter(_facet_q(facet, query.applied.get(facet, [])))
    return queryset


def results(query: CatalogQuery) -> tuple[list[CoursePage], int, int | None]:
    """(courses on this page, or pages 1…page with through_page; total count; next page)."""
    queryset = _ordered(_filter(_base(query), query), query)
    count = queryset.count()
    start = 0 if query.through_page else (query.page - 1) * PAGE_SIZE
    end = query.page * PAGE_SIZE
    courses = list(queryset.select_related("subject", "cover", "locale")[start:end])
    limit = MAX_THROUGH_PAGE if query.through_page else MAX_PAGE
    next_page = query.page + 1 if end < count and query.page < limit else None
    return courses, count, next_page


def facet_counts(query: CatalogQuery, language: str) -> dict[str, list[dict[str, Any]]]:
    """Options present in the catalog (plus selected ones), each with its count (research R5)."""
    from .public import localized_snippets

    base = _base(query)
    out: dict[str, list[dict[str, Any]]] = {}
    for facet in FACETS:
        others = _filter(base, query, skip=facet)
        selected = query.applied.get(facet, [])
        if facet == "duration":
            counts = others.aggregate(
                **{key: Count("pk", filter=q) for key, q in DURATIONS.items()}
            )
            present = {key: n for key, n in counts.items() if n}
            out[facet] = [
                {"value": key, "label": key, "count": counts[key]}
                for key in DURATIONS
                if key in present or key in selected
            ]
            continue
        column = "subject__slug" if facet == "subject" else FIELDS[facet]
        counts = dict(
            others.order_by()
            .values_list(column)
            .annotate(n=Count("pk", distinct=True))
            .values_list(column, "n")
        )
        everywhere = set(base.order_by().values_list(column, flat=True).distinct())
        if facet == "subject":
            subjects = list(public_subjects().filter(slug__in=everywhere | set(selected)))
            names = localized_snippets(subjects, language)
            out[facet] = [
                {
                    "value": subject.slug,
                    "label": names[subject.translation_key].name,
                    "count": counts.get(subject.slug, 0),
                }
                for subject in subjects
            ]
        else:
            out[facet] = [
                {"value": value, "label": value, "count": counts.get(value, 0)}
                for value in CHOICES[facet]
                if value in everywhere or value in selected
            ]
    return out
