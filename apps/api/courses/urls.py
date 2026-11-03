from django.urls import path

from . import documents
from .views import (
    CatalogRowsView,
    CatalogView,
    CourseDetailView,
    CoursePathsView,
    LessonDetailView,
    SubjectDetailView,
    SubjectListView,
)

urlpatterns = [
    path("courses/", CatalogView.as_view(), name="courses-catalog"),
    path("courses/rows/", CatalogRowsView.as_view(), name="courses-rows"),
    path("subjects/", SubjectListView.as_view(), name="subjects-list"),
    path("subjects/<slug:slug>/", SubjectDetailView.as_view(), name="subjects-detail"),
    path("courses/paths/", CoursePathsView.as_view(), name="courses-paths"),
    path("courses/<slug:slug>/", CourseDetailView.as_view(), name="courses-detail"),
    path(
        "courses/<slug:slug>/lessons/<slug:lesson>/",
        LessonDetailView.as_view(),
        name="courses-lesson",
    ),
    path(
        "documents/<int:document_id>/<str:filename>",
        documents.download,
        name="documents-download",
    ),
]
