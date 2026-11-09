from django.urls import re_path

from . import og_views

urlpatterns = [
    re_path(
        r"^(?P<kind>[a-z]+)/(?P<key>[A-Za-z0-9-]+)/(?P<locale>[a-z]{2})-(?P<version>[0-9a-f]{1,32})\.jpg$",
        og_views.card_image,
        name="og-card",
    ),
]
