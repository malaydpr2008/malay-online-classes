from django.urls import path

from . import views

urlpatterns = [
    path("bookmarks/", views.BookmarkListView.as_view(), name="me-bookmarks"),
    path("bookmarks/<str:kind>/<uuid:key>/", views.BookmarkView.as_view(), name="me-bookmark"),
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
    path("progress/merge/", views.ProgressMergeView.as_view(), name="me-progress-merge"),
    path("progress/courses/", views.CourseProgressListView.as_view(), name="me-progress-courses"),
    path("learning/continue/", views.ContinueLearningView.as_view(), name="me-learning-continue"),
    path("learning/courses/", views.LearningCoursesView.as_view(), name="me-learning-courses"),
    path("learning/paths/", views.LearningPathsView.as_view(), name="me-learning-paths"),
    path(
        "learning/paths/<uuid:path_key>/",
        views.LearningPathView.as_view(),
        name="me-learning-path",
    ),
    path(
        "progress/courses/<uuid:course_key>/",
        views.CourseProgressView.as_view(),
        name="me-progress-course",
    ),
]
