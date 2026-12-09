from django.urls import path

from . import api

urlpatterns = [
    path("", api.TelegramView.as_view(), name="me-telegram"),
    path("code/", api.TelegramCodeView.as_view(), name="me-telegram-code"),
]
