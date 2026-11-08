from django.urls import path

from . import views

urlpatterns = [
    path("seo/sitemap/", views.SitemapIndexView.as_view(), name="seo-sitemap"),
    path(
        "seo/sitemap/<slug:section>/",
        views.SitemapSectionView.as_view(),
        name="seo-sitemap-section",
    ),
]
