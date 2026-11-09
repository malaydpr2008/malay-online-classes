from django.urls import path

from . import views

urlpatterns = [
    path("intents/", views.DonationIntentView.as_view(), name="donation-intents"),
]
