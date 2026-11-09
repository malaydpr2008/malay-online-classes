from django.urls import path

from . import views

urlpatterns = [
    path("search/", views.SearchView.as_view(), name="search-preview"),
    path("search/<str:kind>/", views.SearchKindView.as_view(), name="search-kind"),
]
