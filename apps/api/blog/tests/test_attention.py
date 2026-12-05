"""Waiting work (T028): Reviewers see how many articles wait for them; Writers get no count."""

import pytest

from accounts import roles
from accounts.tests.test_admin_2fa import make_user
from blog.tests.factories import article
from blog.wagtail_hooks import articles_to_review, can_publish_articles
from workspace import attention

pytestmark = pytest.mark.django_db


def user(role, email=None):
    return make_user(email or f"{role.replace(' ', '').lower()}@x.com", role=role)[0]


def test_reviewers_count_submitted_articles(pages):
    writer, reviewer, editor = user(roles.WRITER), user(roles.REVIEWER), user(roles.CONTENT_EDITOR)
    for n in range(2):
        page = article(f"Draft {n}", f"draft-{n}", publish=False, owner=writer)
        page.save_revision(user=writer)
        page.get_workflow().start(page, writer)
    article("Not submitted", "not-submitted", publish=False, owner=writer)
    assert articles_to_review(reviewer) == 2
    assert can_publish_articles(reviewer) and not can_publish_articles(writer)
    assert not can_publish_articles(editor)


def test_the_kind_is_registered_after_questions():
    kinds = [kind.key for kind in attention.kinds()]
    assert kinds.index("articles") == kinds.index("questions") + 1
