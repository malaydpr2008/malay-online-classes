from django.urls import path

from . import views

urlpatterns = [
    path("questions/", views.QuestionListView.as_view(), name="questions-list"),
    path("questions/similar/", views.SimilarQuestionsView.as_view(), name="questions-similar"),
    path("questions/<slug:slug>/", views.QuestionDetailView.as_view(), name="questions-detail"),
    path(
        "me/question-suggestions/",
        views.SuggestionListView.as_view(),
        name="me-question-suggestions",
    ),
    path(
        "me/question-suggestions/<int:suggestion_id>/",
        views.SuggestionView.as_view(),
        name="me-question-suggestion",
    ),
    path(
        "me/question-suggestions/<int:suggestion_id>/withdraw/",
        views.SuggestionWithdrawView.as_view(),
        name="me-question-suggestion-withdraw",
    ),
]
