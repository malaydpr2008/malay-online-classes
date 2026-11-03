from django.urls import path

from . import documents
from .views import CourseDetailView, CoursePathsView, LessonDetailView

urlpatterns = [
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
