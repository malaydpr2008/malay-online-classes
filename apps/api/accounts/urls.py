from django.urls import path

from profiles.api import ProfileView

from . import views

urlpatterns = [
    path("", views.MeView.as_view(), name="me"),
    path("session/", views.SessionView.as_view(), name="me-session"),
    path(
        "pages/<int:page_id>/edit-link/",
        views.PageEditLinkView.as_view(),
        name="me-page-edit-link",
    ),
    path("avatar/", views.AvatarView.as_view(), name="me-avatar"),
    path("prompts/", views.PromptView.as_view(), name="me-prompts"),
    path("profile/", ProfileView.as_view(), name="me-profile"),  # slice 019
    path("consents/", views.ConsentListView.as_view(), name="me-consents"),
    path("export/", views.ExportCreateView.as_view(), name="me-export"),
    path("export/<uuid:id>/", views.ExportDetailView.as_view(), name="me-export-detail"),
    path(
        "export/<uuid:id>/download/",
        views.ExportDownloadView.as_view(),
        name="me-export-download",
    ),
    path("deletion/", views.DeletionView.as_view(), name="me-deletion"),
]
