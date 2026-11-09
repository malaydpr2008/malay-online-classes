"""The Shares report (slice 008 US4, FR-016, contracts/permissions.md)."""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from accounts import roles
from cms.tests.factories import staff_client
from courses.tests.factories import course
from qa.tests.factories import answers_site
from sharing.models import ShareEvent

URL = "/cms-admin/reports/shares/"
CAMPAIGN = "courses/algebra-basics"
pytestmark = pytest.mark.django_db


@pytest.fixture
def algebra():
    answers_site()
    page = course()
    key = page.translation_key
    for channel, language in [("whatsapp", "hi"), ("whatsapp", "en"), ("copy", "en")]:
        ShareEvent.objects.create(
            kind="course", key=key, channel=channel, language=language, campaign=CAMPAIGN
        )
    old = ShareEvent.objects.create(
        kind="course", key=key, channel="facebook", language="en", campaign=CAMPAIGN
    )
    ShareEvent.objects.filter(pk=old.pk).update(
        created_at=datetime(2026, 1, 15, 12, tzinfo=ZoneInfo("Asia/Kolkata"))
    )
    return page


def row_of(html: str) -> str:
    return html.split("Algebra basics", 1)[1].split("</tr>", 1)[0]


def test_admin_sees_counts_per_channel(algebra):
    client = staff_client("admin@x.com", roles.ADMIN)
    row = row_of(client.get(URL).content.decode())
    cells = [cell.split("<", 1)[0].strip() for cell in row.split("<td>")[1:]]
    assert cells[:5] == ["Course", "2", "1", "1", "0"]
    assert "<strong>4</strong>" in row


def test_filters_by_date_and_language(algebra):
    client = staff_client("admin@x.com", roles.ADMIN)
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    recent = client.get(URL, {"start": str(today - timedelta(days=1)), "language": "en"})
    assert "<strong>2</strong>" in row_of(recent.content.decode())  # en only, not January
    january = client.get(URL, {"start": "2026-01-01", "end": "2026-01-31"})
    assert "<strong>1</strong>" in row_of(january.content.decode())


def test_csv_export(algebra):
    client = staff_client("admin@x.com", roles.ADMIN)
    response = client.get(URL, {"export": "csv"})
    assert response["Content-Type"].startswith("text/csv")
    lines = response.content.decode().splitlines()
    assert lines[0] == "Title,Type,Path,whatsapp,facebook,copy,native,total"
    assert lines[1] == "Algebra basics,Course,/courses/algebra-basics,2,1,1,0,4"


@pytest.mark.parametrize("role", [roles.CONTENT_EDITOR, roles.REVIEWER, roles.INSTRUCTOR])
def test_other_roles_are_refused(algebra, role):
    client = staff_client(f"{role.replace(' ', '').lower()}@x.com", role)
    assert client.get(URL).status_code in (302, 403)
    assert "reports/shares" not in client.get("/cms-admin/").content.decode()


def test_admin_menu_lists_the_report(algebra):
    client = staff_client("admin@x.com", roles.ADMIN)
    assert "reports/shares" in client.get("/cms-admin/").content.decode()


def test_anonymous_is_sent_to_login(client):
    assert client.get(URL).status_code == 302
