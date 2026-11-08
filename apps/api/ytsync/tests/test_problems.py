"""US3/FR-014: one email per problem, to the right people, in their language."""

import pytest
from django.core import mail

from accounts.roles import ADMIN, CONTENT_EDITOR
from courses.models import LessonPage
from ytsync import problems
from ytsync.models import ProblemKind, SyncProblem

from .factories import make_link, publish, run, staff

pytestmark = pytest.mark.django_db


@pytest.fixture
def linker(db):
    return staff(CONTENT_EDITOR, "linker@x.com", language="hi")


@pytest.fixture
def admin(db):
    return staff(ADMIN, "boss@x.com")


@pytest.fixture
def link(series, chapter, linker, admin):
    link = make_link(chapter=chapter, user=linker)
    run(link)
    for lesson in LessonPage.objects.descendant_of(chapter):
        publish(lesson)
    mail.outbox.clear()
    return link


def sync(link, variant, capture):
    with capture(execute=True):
        run(link, variant)


def test_unavailable_emails_the_linker_once_in_hindi(link, django_capture_on_commit_callbacks):
    sync(link, "v3", django_capture_on_commit_callbacks)
    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.to == ["linker@x.com"]
    assert "YouTube पर उपलब्ध नहीं है" in message.subject and "Physics on YouTube" in message.subject
    assert "Velocity and acceleration" in message.body
    assert "/cms-admin/youtube-sync/" in message.body
    sync(link, "v3", django_capture_on_commit_callbacks)  # still private: no second email
    assert len(mail.outbox) == 1
    assert SyncProblem.objects.get().alerted_at is not None


def test_cleared_problem_is_silent_and_can_reopen(link, django_capture_on_commit_callbacks):
    sync(link, "v3", django_capture_on_commit_callbacks)
    sync(link, "", django_capture_on_commit_callbacks)
    assert len(mail.outbox) == 1  # coming back sends nothing
    sync(link, "v3", django_capture_on_commit_callbacks)
    assert len(mail.outbox) == 2  # a new problem
    assert SyncProblem.objects.count() == 2


def test_left_playlist_email_in_english(link, linker, django_capture_on_commit_callbacks):
    linker.preferred_language = "en"
    linker.save()
    sync(link, "v4", django_capture_on_commit_callbacks)
    assert len(mail.outbox) == 1
    assert mail.outbox[0].subject == 'A video left the playlist for "Physics on YouTube"'
    assert "Keep on the website" in mail.outbox[0].body


def test_admins_when_linker_is_gone(link, linker, django_capture_on_commit_callbacks):
    linker.is_active = False
    linker.save()
    sync(link, "v3", django_capture_on_commit_callbacks)
    assert [m.to for m in mail.outbox] == [["boss@x.com"]]


def test_key_problems_go_to_admins(link, django_capture_on_commit_callbacks):
    sync(link, "key_invalid", django_capture_on_commit_callbacks)
    assert [m.to for m in mail.outbox] == [["boss@x.com"]]
    assert "API key" in mail.outbox[0].subject
    problem = SyncProblem.objects.get(kind=ProblemKind.KEY_REJECTED)
    assert problem.link is None
    sync(link, "", django_capture_on_commit_callbacks)  # a good run clears it
    problem.refresh_from_db()
    assert problem.cleared_at is not None


def test_unreadable_playlist_problem(link, django_capture_on_commit_callbacks):
    sync(link, "unreadable", django_capture_on_commit_callbacks)
    assert SyncProblem.objects.get(kind=ProblemKind.PLAYLIST_UNREADABLE).link == link
    assert "नहीं पढ़ पा रहे" in mail.outbox[0].subject  # the linker reads Hindi
    assert link.items.count() == 3  # nothing changed on the site


def test_open_problem_is_idempotent(link):
    first = problems.open_problem(ProblemKind.CEILING_REACHED, detail="x")
    assert first is not None
    assert problems.open_problem(ProblemKind.CEILING_REACHED, detail="x") is None
