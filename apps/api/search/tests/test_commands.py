from io import StringIO

import pytest
from django.core.management import call_command

from search.models import SearchDocument, SearchEmbedding
from search.tests.factories import library

pytestmark = pytest.mark.django_db


def run(*args):
    out = StringIO()
    call_command("search_index", *args, stdout=out)
    return out.getvalue()


def test_status_rebuild_embed():
    library()
    SearchDocument.objects.all().delete()
    SearchEmbedding.objects.all().delete()
    assert "lesson" in run("--status")
    assert "rebuilt: 7 indexed" in run("--rebuild")
    assert "embedded: 7" in run("--embed")
    status = run()
    assert "lesson" in status and "pending" in status


def test_rebuild_does_not_truncate():
    library()
    before = set(SearchDocument.objects.values_list("pk", flat=True))
    run("--rebuild")
    assert set(SearchDocument.objects.values_list("pk", flat=True)) == before
