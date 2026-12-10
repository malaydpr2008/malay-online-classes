from django.urls import path

from . import api

urlpatterns = [path("webhook/", api.webhook, name="telegram-webhook")]
