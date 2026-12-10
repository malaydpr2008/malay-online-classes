from django.urls import path

from . import api

urlpatterns = [
    path("", api.TelegramView.as_view(), name="me-telegram"),
    path("groups/", api.TelegramGroupsView.as_view(), name="me-telegram-groups"),
    path("code/", api.TelegramCodeView.as_view(), name="me-telegram-code"),
]
