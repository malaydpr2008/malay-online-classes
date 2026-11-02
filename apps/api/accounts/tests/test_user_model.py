import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

User = get_user_model()
pytestmark = pytest.mark.django_db


def test_email_is_normalised_to_lower_case_on_save():
    user = User.objects.create_user(email="  Learner@Example.COM ", password="pw-123456789")
    user.refresh_from_db()
    assert user.email == "learner@example.com"


def test_email_is_unique_case_insensitive():
    User.objects.create_user(email="a@x.com", password="pw-123456789")
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.create_user(email="A@x.com", password="pw-123456789")


def test_email_is_unique_even_when_saved_bypassing_normalisation():
    User.objects.create_user(email="b@x.com", password="pw-123456789")
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.bulk_create([User(email="B@X.com")])


def test_create_user_rejects_empty_email():
    with pytest.raises(ValueError):
        User.objects.create_user(email="", password="pw-123456789")
    with pytest.raises(ValueError):
        User.objects.create_user(email="   ", password="pw-123456789")


def test_create_user_defaults():
    user = User.objects.create_user(email="c@x.com", password="pw-123456789")
    assert user.is_active is True
    assert user.is_staff is False
    assert user.is_superuser is False
    assert user.preferred_language == "en"
    assert user.full_name == ""
    assert user.phone == ""
    assert user.check_password("pw-123456789")


def test_create_superuser_forces_staff_and_superuser_flags():
    admin = User.objects.create_superuser(email="admin@x.com", password="pw-123456789")
    assert admin.is_staff is True
    assert admin.is_superuser is True
    with pytest.raises(ValueError):
        User.objects.create_superuser(email="a2@x.com", password="pw-123456789", is_staff=False)
    with pytest.raises(ValueError):
        User.objects.create_superuser(email="a3@x.com", password="pw-123456789", is_superuser=False)


def test_username_field_is_email():
    assert User.USERNAME_FIELD == "email"
    assert User.EMAIL_FIELD == "email"


@pytest.mark.parametrize("phone", ["", "+919876543210", "+14155550123"])
def test_phone_accepts_blank_or_e164(phone):
    user = User(email="p@x.com", phone=phone)
    user.set_unusable_password()
    user.full_clean()


@pytest.mark.parametrize("phone", ["9876543210", "+0123456789", "+91 98765 43210", "+1234567"])
def test_phone_rejects_non_e164(phone):
    user = User(email="p@x.com", phone=phone)
    user.set_unusable_password()
    with pytest.raises(ValidationError) as exc:
        user.full_clean()
    assert "phone" in exc.value.message_dict


def test_preferred_language_choices_are_en_and_hi():
    field = User._meta.get_field("preferred_language")
    assert field.choices is not None
    assert [c[0] for c in field.choices] == ["en", "hi"]
    assert field.default == "en"
    user = User(email="l@x.com", preferred_language="fr")
    user.set_unusable_password()
    with pytest.raises(ValidationError):
        user.full_clean()


def test_field_limits():
    assert User._meta.get_field("email").max_length == 254
    assert User._meta.get_field("full_name").max_length == 150
    assert User._meta.get_field("phone").max_length == 20
