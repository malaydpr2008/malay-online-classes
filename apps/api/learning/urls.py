from django.urls import path

from . import views

urlpatterns = [
    path(
        "progress/lessons/<uuid:lesson_key>/",
        views.LessonProgressView.as_view(),
        name="me-progress-lesson",
    ),
    path(
        "progress/lessons/<uuid:lesson_key>/complete/",
        views.LessonCompleteView.as_view(),
        name="me-progress-lesson-complete",
    ),
    path(
        "progress/courses/<uuid:course_key>/",
        views.CourseProgressView.as_view(),
        name="me-progress-course",
    ),
]
