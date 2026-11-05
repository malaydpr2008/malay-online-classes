from django.urls import path

from . import views

urlpatterns = [
    path(
        "engagement/<str:kind>/<uuid:key>/",
        views.EngagementSummaryView.as_view(),
        name="engagement-summary",
    ),
    path("me/likes/<str:kind>/<uuid:key>/", views.LikeView.as_view(), name="me-like"),
    path(
        "engagement/<str:kind>/<uuid:key>/comments/",
        views.CommentListView.as_view(),
        name="comments",
    ),
    path("comments/<int:comment_id>/", views.CommentView.as_view(), name="comment"),
    path(
        "comments/<int:comment_id>/report/",
        views.CommentReportView.as_view(),
        name="comment-report",
    ),
    path(
        "comments/<int:comment_id>/replies/",
        views.CommentRepliesView.as_view(),
        name="comment-replies",
    ),
]
