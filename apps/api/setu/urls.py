"""Addresses with an institute in them start with `institutes/<slug>/`: their view must be an
`InstituteView` (`tests/test_apart.py` tries each of them as somebody from elsewhere)."""

from django.urls import path

from . import api

urlpatterns = [
    path("", api.OverviewView.as_view(), name="setu"),
    path("applications/", api.ApplicationsView.as_view(), name="setu-applications"),
    path("applications/<slug:slug>/", api.ApplicationView.as_view(), name="setu-application"),
    path("code/", api.CodeView.as_view(), name="setu-code"),
    path("code/check/", api.CodeCheckView.as_view(), name="setu-code-check"),
    path("invites/<str:token>/", api.InvitationView.as_view(), name="setu-invitation"),
    path("institutes/<slug:slug>/", api.InstituteDetailView.as_view(), name="setu-institute"),
    path("institutes/<slug:slug>/people/", api.PeopleView.as_view(), name="setu-people"),
    path("institutes/<slug:slug>/people/<int:pk>/", api.PersonView.as_view(), name="setu-person"),
    path("institutes/<slug:slug>/invites/", api.InvitesView.as_view(), name="setu-invites"),
    path(
        "institutes/<slug:slug>/invites/<int:pk>/",
        api.InviteDetailView.as_view(),
        name="setu-invite",
    ),
    path("institutes/<slug:slug>/records/", api.RecordsView.as_view(), name="setu-records"),
]
