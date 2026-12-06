from django.urls import path

from .views import (
    PagePathsView,
    PreviewView,
    ResolvePageView,
    SavedBlockPreviewView,
    SiteChromeView,
)

urlpatterns = [
    path("pages/resolve/", ResolvePageView.as_view(), name="cms-page-resolve"),
    path("pages/paths/", PagePathsView.as_view(), name="cms-page-paths"),
    path("site/", SiteChromeView.as_view(), name="cms-site"),
    path("preview/", PreviewView.as_view(), name="cms-preview"),
    path("saved-block-preview/", SavedBlockPreviewView.as_view(), name="cms-saved-block-preview"),
]
