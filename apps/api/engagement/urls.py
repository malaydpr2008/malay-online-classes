from django.urls import path

from . import views

urlpatterns = [
    path(
        "engagement/<str:kind>/<uuid:key>/",
        views.EngagementSummaryView.as_view(),
        name="engagement-summary",
    ),
    path("me/likes/<str:kind>/<uuid:key>/", views.LikeView.as_view(), name="me-like"),
]
