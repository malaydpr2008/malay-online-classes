from django.apps import AppConfig


class WorkspaceConfig(AppConfig):
    """The staff workspace: branding, dashboard, menu and reports of /cms-admin/ (slice 015).

    Listed before `wagtail.admin` so its `wagtailadmin/*` templates extend and win over Wagtail's.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "workspace"
