from django.urls import path

from . import views

urlpatterns = [
    path("", views.BlogView.as_view(), name="blog-home"),
    path("articles/", views.ArticleListView.as_view(), name="blog-articles"),
    path("feed/", views.FeedView.as_view(), name="blog-feed"),
    path("articles/<slug:slug>/", views.ArticleDetailView.as_view(), name="blog-article"),
]
