from django.apps import AppConfig


class ProfilesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "profiles"
    verbose_name = "Member profiles"

    def ready(self) -> None:
        from auditlog.registry import auditlog

        from .models import ProfileChoice, ProfileQuestion

        # Admins' changes to the questions (019 FR-018). Members' answers are not audit-logged:
        # they are the member's own data, exported and deleted with the account (research R9).
        auditlog.register(ProfileQuestion)
        auditlog.register(ProfileChoice)
