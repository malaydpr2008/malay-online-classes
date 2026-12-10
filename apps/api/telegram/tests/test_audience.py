"""022 US2: who a message is for. The query and `joining.matches` must always agree (R8)."""

import pytest
from django.utils import timezone

from profiles.models import ProfileAnswer, ProfileQuestion
from telegram import audience, joining
from telegram.models import Chat, Membership, Post, TelegramAccount

from .groups import GROUP, connected, make_chat, make_event, make_post

pytestmark = pytest.mark.django_db


def answer(user, key: str, *choices: str) -> None:
    ProfileAnswer.objects.create(
        user=user, question=ProfileQuestion.objects.get(key=key), choices=list(choices)
    )


def question_keys() -> tuple[str, list[str], str, list[str]]:
    """Two questions with choices that always show."""
    found = [
        question
        for question in ProfileQuestion.objects.filter(archived=False, shown_if=None)
        if question.has_choices and question.choices.count() > 2
    ]
    first, second = found[0], found[1]

    def keys(question) -> list[str]:
        return list(question.choices.values_list("key", flat=True)[:3])

    return first.key, keys(first), second.key, keys(second)


@pytest.fixture
def people():
    one, ones, two, twos = question_keys()
    made = [connected(f"p{n}@example.com", 100 + n) for n in range(6)]
    answer(made[0], one, ones[0])
    answer(made[1], one, ones[1])
    answer(made[1], two, twos[0])
    answer(made[2], one, ones[0], ones[2])
    answer(made[2], two, twos[1])
    for user in (made[0], made[3]):
        user.phone = user.verified_phone = f"+9190000000{user.pk % 100:02d}"
        user.save()
    made[4].phone = "+919111111111"  # given, not verified
    made[4].save()
    return made


def test_the_query_agrees_with_the_rule_for_one_person(people):
    one, ones, two, twos = question_keys()
    wanted = [
        {},
        {"answers": {one: [ones[0]]}},
        {"answers": {one: ones[:2]}},
        {"answers": {one: [ones[0]], two: [twos[1]]}},
        {"answers": {one: ones, two: twos[:1]}, "verified": True},
        {"answers": {"no-such-question": ["x"]}},
        {"verified": True},
    ]
    for chosen in wanted:
        chat, post = Chat(audience=chosen), make_post(to="members", audience=chosen)
        fits = {user.pk for user in people if joining.matches(chat, joining.Viewer.of(user))}
        found = set(audience.accounts_for(post).values_list("user_id", flat=True))
        assert found == fits, chosen


def test_an_answer_that_is_hidden_now_does_not_count(people):
    hidden = ProfileQuestion.objects.filter(shown_if__isnull=False, archived=False).first()
    if hidden is None or not hidden.choices.exists():
        pytest.skip("no question with a condition in the starting set")
    key = hidden.choices.first().key
    answer(people[5], hidden.key, key)
    post = make_post(to="members", audience={"answers": {hidden.key: [key]}})
    assert not audience.accounts_for(post).filter(user=people[5]).exists()


def test_only_people_in_the_chosen_chats(people):
    here, other = make_chat(), make_chat(GROUP - 1)
    Membership.objects.create(chat=here, user=people[0])
    Membership.objects.create(chat=here, user=people[1], state="left")
    Membership.objects.create(chat=other, user=people[2])
    post = make_post(to="members", audience={"chats": [here.pk]})
    assert {a.user_id for a in audience.accounts_for(post)} == {people[0].pk}
    post.audience = {"chats": [here.pk, other.pk]}
    assert audience.numbers(post).get == 2
    assert audience.words(post.audience) == f"in {here.title}, {other.title}"


def test_the_numbers_say_who_will_not_get_it(people):
    now = timezone.now()
    TelegramAccount.objects.filter(user=people[0]).update(updates_off_at=now)
    TelegramAccount.objects.filter(user=people[1]).update(blocked_at=now, updates_off_at=now)
    people[2].is_active = False
    people[2].save()
    found = audience.numbers(Post(to="members"))
    assert (found.get, found.off, found.blocked, found.wont) == (3, 1, 1, 2)


def test_an_events_message_is_for_those_who_may_come(people):
    event = make_event()
    for user, answered in zip(people, ("going", "maybe", "not_going"), strict=False):
        event.answers.create(person=str(user.pk), user=user, answer=answered)
    event.answers.create(person="visitor", answer="going")
    post = Post(to="members", event=event, part="reminder_1h")
    found = {account.user_id for account in audience.receivers(post)}
    assert found == {people[0].pk, people[1].pk}
