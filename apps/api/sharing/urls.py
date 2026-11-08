from django.urls import path

from . import views

urlpatterns = [
    path("share-events/", views.ShareEventView.as_view(), name="share-events"),
    path("seo/sitemap/", views.SitemapIndexView.as_view(), name="seo-sitemap"),
    path(
        "seo/sitemap/<slug:section>/",
        views.SitemapSectionView.as_view(),
        name="seo-sitemap-section",
    ),
]
