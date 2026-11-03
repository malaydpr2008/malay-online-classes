from django.urls import path

from . import documents
from .views import (
    CatalogRowsView,
    CatalogView,
    CourseDetailView,
    CoursePathsView,
    LearningPathDetailView,
    LearningPathListView,
    LessonDetailView,
    MasterclassView,
    RedirectResolveView,
    SubjectDetailView,
    SubjectListView,
)

urlpatterns = [
    path("redirects/resolve/", RedirectResolveView.as_view(), name="redirects-resolve"),
    path("courses/", CatalogView.as_view(), name="courses-catalog"),
    path("courses/rows/", CatalogRowsView.as_view(), name="courses-rows"),
    path("subjects/", SubjectListView.as_view(), name="subjects-list"),
    path("learning-paths/", LearningPathListView.as_view(), name="learning-paths-list"),
    path(
        "learning-paths/<slug:slug>/",
        LearningPathDetailView.as_view(),
        name="learning-paths-detail",
    ),
    path("subjects/<slug:slug>/", SubjectDetailView.as_view(), name="subjects-detail"),
    path("courses/paths/", CoursePathsView.as_view(), name="courses-paths"),
    path("masterclasses/<slug:slug>/", MasterclassView.as_view(), name="masterclasses-detail"),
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
