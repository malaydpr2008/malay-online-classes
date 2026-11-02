from django.urls import path

from . import views

urlpatterns = [
    path("", views.MeView.as_view(), name="me"),
    path("avatar/", views.AvatarView.as_view(), name="me-avatar"),
]
