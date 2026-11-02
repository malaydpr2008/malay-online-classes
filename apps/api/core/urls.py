from django.urls import path

from . import views

urlpatterns = [
    path("health/", views.HealthReadinessView.as_view(), name="health-readiness"),
    path("health/live/", views.HealthLivenessView.as_view(), name="health-liveness"),
    path("internal/uploads/hook/", views.UploadHookView.as_view(), name="uploads-hook"),
]
