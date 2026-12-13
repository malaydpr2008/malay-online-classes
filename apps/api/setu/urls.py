"""Addresses with an institute in them start with `institutes/<slug>/`: their view must be an
`InstituteView` (`tests/test_apart.py` tries each of them as somebody from elsewhere)."""

from django.urls import path

from . import api, api_attendance, api_documents, api_members, api_pages, api_students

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
    # slice 025
    path("centre/", api_members.CentreView.as_view(), name="setu-centre"),
    path("open/<slug:slug>/", api_members.OpenInstituteView.as_view(), name="setu-open"),
    path("open/<slug:slug>/registrations/", api_members.SendView.as_view(), name="setu-send"),
    path(
        "open/<slug:slug>/pictures/<int:pk>/",
        api_pages.OpenPictureView.as_view(),
        name="setu-open-picture",
    ),
    path("my/registrations/", api_members.MyRegistrationsView.as_view(), name="setu-mine"),
    path("my/registrations/<int:pk>/", api_members.MyRegistrationView.as_view(), name="setu-my"),
    path("my/students/", api_members.MyStudentsView.as_view(), name="setu-my-students"),
    path(
        "my/students/<int:pk>/documents/<int:doc>.pdf",
        api_members.MyDocumentPdfView.as_view(),
        name="setu-my-document",
    ),
    path("join/<str:code>/", api_members.JoinView.as_view(), name="setu-join"),
    *(
        path(f"institutes/<slug:slug>/{rest}", view.as_view(), name=f"setu-{name}")
        for rest, view, name in [
            ("courses/", api_students.CoursesView, "courses"),
            ("courses/<int:pk>/", api_students.CourseView, "course"),
            ("batches/", api_students.BatchesView, "batches"),
            ("batches/<int:pk>/", api_students.BatchView, "batch"),
            ("batches/<int:pk>/students/", api_students.BatchStudentsView, "batch-students"),
            ("batches/<int:pk>/photos/<int:paper>/", api_students.BatchPhotoView, "batch-photo"),
            ("form/", api_students.FormView, "form"),
            ("form.pdf", api_students.FormPdfView, "form-pdf"),
            ("page/", api_pages.PageView, "page"),
            ("page/send/", api_pages.PageSendView, "page-send"),
            ("page/pictures/", api_pages.PageFilesView, "page-pictures"),
            ("page/pictures/<int:pk>/", api_pages.PageFileView, "page-picture"),
            ("registrations/", api_students.RegistrationsView, "registrations"),
            ("registrations/<int:pk>/", api_students.RegistrationView, "registration"),
            ("registrations/<int:pk>/contact/", api_students.RegistrationContactView, "contact"),
            ("registrations/<int:pk>/waiting/", api_students.RegistrationWaitingView, "waiting"),
            ("registrations/<int:pk>/decline/", api_students.RegistrationDeclineView, "decline"),
            ("registrations/<int:pk>/accept/", api_students.RegistrationAcceptView, "accept"),
            ("students/", api_students.StudentsView, "students"),
            ("students/<int:pk>/", api_students.StudentView, "student"),
            ("students.csv", api_students.DownloadView, "students-file"),
            ("students/<int:pk>/slip/", api_students.SlipView, "slip"),
            ("students/<int:pk>/form.pdf", api_students.StudentFormView, "student-form"),
            ("students/<int:pk>/papers/", api_students.StudentPapersView, "student-papers"),
            (
                "students/<int:pk>/papers/<int:paper>/",
                api_students.StudentPaperView,
                "student-paper",
            ),
            ("students/<int:pk>/log/", api_students.StudentLogView, "student-log"),
            # slice 026
            ("documents/", api_documents.DocumentsView, "documents"),
            ("documents/settings/", api_documents.DocumentSettingsView, "documents-settings"),
            ("documents/receipts/", api_documents.ReceiptsView, "receipts"),
            ("documents/<int:pk>/", api_documents.DocumentView, "document"),
            ("documents/<int:pk>.pdf", api_documents.DocumentPdfView, "document-pdf"),
            ("documents/<int:pk>/cancel/", api_documents.DocumentCancelView, "document-cancel"),
            ("receipts.csv", api_documents.ReceiptsFileView, "receipts-file"),
            ("students/<int:pk>/documents/admission/", api_documents.AdmissionView, "admission"),
            ("students/<int:pk>/documents/studies/", api_documents.StudiesView, "studies"),
            ("students/<int:pk>/documents/card/", api_documents.CardView, "card"),
            ("batches/<int:pk>/cards/", api_documents.BatchCardsView, "batch-cards"),
            ("today/", api_attendance.TodayView, "today"),
            ("batches/<int:pk>/days/<str:day>/", api_attendance.DayView, "day"),
            ("batches/<int:pk>/days/<str:day>/log/", api_attendance.DayLogView, "day-log"),
            ("batches/<int:pk>/attendance.pdf", api_attendance.SheetPdfView, "attendance-pdf"),
            ("batches/<int:pk>/attendance.csv", api_attendance.SheetFileView, "attendance-file"),
            (
                "students/<int:pk>/access/<int:access>/",
                api_students.StudentAccessView,
                "student-access",
            ),
        ]
    ),
]
