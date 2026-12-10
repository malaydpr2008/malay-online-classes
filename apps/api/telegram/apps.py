from django.apps import AppConfig


class TelegramConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "telegram"
    verbose_name = "Telegram"

    def ready(self) -> None:
        from auditlog.registry import auditlog

        from .models import Chat, JoinRequest, Membership, Post, TelegramSettings

        # Who opened Telegram to all members (020 FR-022). Members' connections are not
        # audit-logged: they are the member's own data, and their consents are the record.
        auditlog.register(TelegramSettings)
        # What staff do with chats, people in them and posts (021 FR-001): the decision, never a
        # text or a person's name (`__str__` of each is a number, of a chat its title)
        auditlog.register(Chat, include_fields=["audience", "join_mode", "removed_at"])
        auditlog.register(JoinRequest, include_fields=["state", "decided_by"])
        auditlog.register(Membership, include_fields=["state", "muted_until"])
        auditlog.register(Post, include_fields=["status", "send_at"])
