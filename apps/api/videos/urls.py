from django.urls import path

from . import views

urlpatterns = [
    path("videos/embed/<str:token>/", views.EmbedView.as_view(), name="videos-embed"),
    path("videos/youtube/", views.YouTubeVideoView.as_view(), name="videos-add-youtube"),
    path("videos/upload-tickets/", views.UploadTicketView.as_view(), name="videos-upload-ticket"),
    path("videos/uploads/<str:upload_id>/", views.UploadLookupView.as_view(),
         name="videos-by-upload"),
    path("videos/<int:pk>/status/", views.VideoStatusView.as_view(), name="videos-status"),
    path("videos/<int:pk>/retry/", views.RetryView.as_view(), name="videos-retry"),
]  # fmt: skip
