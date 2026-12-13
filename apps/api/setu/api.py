"""`/api/v1/setu/` (specs/024-vidya-setu/contracts/api.md).

Every address with an institute in it is an `InstituteView`: it finds the signed-in person's own
place in that institute, or answers 404 (FR-014). Nothing here decides a rule of its own: that is
`services.py`, `step.py` and `access.py`.
"""

from __future__ import annotations

from typing import Any, cast

from django.http import Http404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_field
from rest_framework import serializers, status
from rest_framework.exceptions import APIException
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import SAFE_METHODS, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.models import User, e164_validator
from accounts.phones import normalize
from accounts.tasks import mask_address
from telegram.access import reaches
from telegram.texts import site_url

from . import access, addresses, form, papers, services, step
from .models import Institute, Invite, Person, Record, Role

RECORDS_SHOWN = 100
GATES = ["telegram", "code", "open"]
ROLES = Role.choices


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT


class Closed(APIException):
    status_code = status.HTTP_403_FORBIDDEN


def _user(request: Request) -> User:
    return cast(User, request.user)


def _conflict(error: services.Refused) -> Conflict:
    return Conflict({"code": error.code})


# ── What travels ─────────────────────────────────────────────────────────────────────────────


class PlaceSerializer(serializers.Serializer):
    """One institute in "my institutes": a place in it, or an application of one's own."""

    slug = serializers.CharField()
    name = serializers.CharField()
    city = serializers.CharField()
    status = serializers.ChoiceField(choices=Institute.Status.choices)
    reason = serializers.CharField()
    roles = serializers.ListField(child=serializers.ChoiceField(choices=ROLES))


class SetuSerializer(serializers.Serializer):
    may_apply = serializers.BooleanField()
    telegram = serializers.BooleanField()
    institutes = PlaceSerializer(many=True)


class ApplicationSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=Institute.Kind.choices)
    name = serializers.CharField(max_length=120)
    city = serializers.CharField(max_length=80)
    address = serializers.CharField(max_length=300)
    phone = serializers.CharField(max_length=32)
    teaches = serializers.CharField(max_length=500)

    def validate_phone(self, value: str) -> str:
        phone = normalize(value)
        e164_validator(phone)
        return phone


class ApplicationFormSerializer(ApplicationSerializer):
    """What the form sends: multipart, the paper with it. A correction may leave the paper out."""

    paper = serializers.FileField(required=False)


class InstituteSerializer(serializers.Serializer):
    """With `gate` not `open`, the details are null: only what the gate's page needs."""

    slug = serializers.CharField()
    name = serializers.CharField()
    status = serializers.ChoiceField(choices=Institute.Status.choices)
    reason = serializers.CharField()
    roles = serializers.ListField(child=serializers.ChoiceField(choices=ROLES))
    gate = serializers.ChoiceField(choices=GATES)
    city = serializers.CharField(allow_null=True)
    address = serializers.CharField(allow_null=True)
    phone = serializers.CharField(allow_null=True)
    teaches = serializers.CharField(allow_null=True)


class DetailsSerializer(serializers.Serializer):
    city = serializers.CharField(max_length=80, required=False)
    address = serializers.CharField(max_length=300, required=False)
    phone = serializers.CharField(max_length=32, required=False)
    teaches = serializers.CharField(max_length=500, required=False)

    def validate_phone(self, value: str) -> str:
        phone = normalize(value)
        e164_validator(phone)
        return phone


class PersonSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    email = serializers.CharField(allow_null=True, help_text="For heads only")
    roles = serializers.ListField(child=serializers.ChoiceField(choices=ROLES))
    since = serializers.DateTimeField()
    me = serializers.BooleanField()


class RolesSerializer(serializers.Serializer):
    roles = serializers.ListField(
        child=serializers.ChoiceField(choices=ROLES), allow_empty=False, max_length=len(ROLES)
    )


class InviteRequestSerializer(RolesSerializer):
    name = serializers.CharField(max_length=80)


class InviteSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    roles = serializers.ListField(child=serializers.ChoiceField(choices=ROLES))
    expires_at = serializers.DateTimeField()


class NewInviteSerializer(InviteSerializer):
    url = serializers.URLField(help_text="Shown this one time")


class InvitationSerializer(serializers.Serializer):
    """What the person with the link reads before they accept."""

    institute = serializers.CharField()
    city = serializers.CharField()
    roles = serializers.ListField(child=serializers.ChoiceField(choices=ROLES))


class AcceptedSerializer(serializers.Serializer):
    slug = serializers.CharField()


@extend_schema_field(OpenApiTypes.OBJECT)
class DetailField(serializers.JSONField):
    pass


class RecordSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=Record.Action.choices)
    actor = serializers.CharField(allow_null=True, help_text="Null: a former person")
    subject = serializers.CharField(allow_null=True)
    detail = DetailField()
    at = serializers.DateTimeField()


class StepCheckSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=12)


# ── Views ────────────────────────────────────────────────────────────────────────────────────


class SetuView(APIView):
    """Never cached, and every change counts against one limit per person."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "setu_write"

    def get_throttles(self) -> list[Any]:
        return [] if self.request.method in SAFE_METHODS else super().get_throttles()

    def handle_exception(self, exc: Exception) -> Response:
        """A rule that says no is an answer: 409 with its code, 400 for what was typed."""
        if isinstance(exc, services.Refused):
            exc = _conflict(exc)
        elif isinstance(exc, form.Wrong):
            exc = serializers.ValidationError({key: [code] for key, code in exc.errors.items()})
        return super().handle_exception(exc)

    def finalize_response(self, *args: Any, **kwargs: Any) -> Any:
        response = super().finalize_response(*args, **kwargs)
        response["Cache-Control"] = "private, no-store"
        return response


class OverviewView(SetuView):
    @extend_schema(operation_id="setu_retrieve", tags=["setu"], responses={200: SetuSerializer})
    def get(self, request: Request) -> Response:
        user = _user(request)
        places = [(person.institute, person.roles) for person in Person.objects.held_by(user)]
        mine: list[tuple[Institute, list[str]]] = [
            (institute, []) for institute in access.applications_of(user)
        ]
        body = {
            "may_apply": access.may_apply(user),
            "telegram": reaches(user),
            "institutes": [
                {
                    "slug": institute.slug,
                    "name": institute.name,
                    "city": institute.city,
                    "status": institute.status,
                    "reason": institute.reason,
                    "roles": roles,
                }
                for institute, roles in [*places, *mine]
            ],
        }
        return Response(SetuSerializer(body).data)


def _paper(request: Request) -> services.Paper | None:
    upload = request.FILES.get("paper")
    if upload is None:
        return None
    try:
        return papers.read(upload)
    except papers.BadPaper as error:
        raise serializers.ValidationError({"paper": [str(error)]}) from None


class ApplicationsView(SetuView):
    parser_classes = [MultiPartParser, FormParser]
    throttle_scope = "setu_apply"

    @extend_schema(
        operation_id="setu_applications_create",
        tags=["setu"],
        request={"multipart/form-data": ApplicationFormSerializer},
        responses={
            201: AcceptedSerializer,
            404: OpenApiResponse(description="Not open to this member"),
            409: OpenApiResponse(description="telegram_missing, already_waiting"),
        },
    )
    def post(self, request: Request) -> Response:
        user = _user(request)
        if not access.may_apply(user):
            raise Http404
        serializer = ApplicationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        paper = _paper(request)
        if paper is None:
            raise serializers.ValidationError({"paper": ["required"]})
        try:
            institute = services.apply(user, serializer.validated_data, paper)
        except services.Refused as error:
            raise _conflict(error) from None
        return Response(
            AcceptedSerializer({"slug": institute.slug}).data, status=status.HTTP_201_CREATED
        )


class ApplicationView(SetuView):
    """The applicant's own application, until it is approved."""

    parser_classes = [MultiPartParser, FormParser]
    throttle_scope = "setu_apply"

    def _mine(self, request: Request, slug: str) -> Institute:
        for institute in access.applications_of(_user(request)):
            if institute.slug == slug:
                return institute
        raise Http404

    @extend_schema(
        operation_id="setu_applications_retrieve",
        tags=["setu"],
        responses={200: ApplicationSerializer},
    )
    def get(self, request: Request, slug: str) -> Response:
        return Response(ApplicationSerializer(self._mine(request, slug)).data)

    @extend_schema(
        operation_id="setu_applications_update",
        tags=["setu"],
        request={"multipart/form-data": ApplicationFormSerializer},
        responses={
            200: AcceptedSerializer,
            409: OpenApiResponse(description="already_decided, already_waiting"),
        },
    )
    def put(self, request: Request, slug: str) -> Response:
        institute = self._mine(request, slug)
        serializer = ApplicationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        paper = _paper(request)
        try:
            services.correct(institute, _user(request), serializer.validated_data, paper)
        except services.Refused as error:
            raise _conflict(error) from None
        return Response(AcceptedSerializer({"slug": institute.slug}).data)


# ── The head's second step ───────────────────────────────────────────────────────────────────


def _only_heads(user: User) -> None:
    if not any(person.is_head for person in Person.objects.held_by(user)):
        raise Http404


class CodeView(SetuView):
    throttle_scope = "setu_code"

    @extend_schema(
        operation_id="setu_code_create",
        tags=["setu"],
        request=None,
        responses={204: None, 409: OpenApiResponse(description="telegram_missing")},
    )
    def post(self, request: Request) -> Response:
        user = _user(request)
        _only_heads(user)
        if not step.send(user):
            raise Conflict({"code": "telegram_missing"})
        return Response(status=status.HTTP_204_NO_CONTENT)


class CodeCheckView(SetuView):
    @extend_schema(
        operation_id="setu_code_check",
        tags=["setu"],
        request=StepCheckSerializer,
        responses={204: None, 400: OpenApiResponse(description="code: wrong, expired")},
    )
    def post(self, request: Request) -> Response:
        user = _user(request)
        _only_heads(user)
        serializer = StepCheckSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        typed = "".join(serializer.validated_data["code"].split())
        result = step.check(user, typed)
        if result != "ok":
            return Response({"code": result}, status=status.HTTP_400_BAD_REQUEST)
        step.remember(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


# ── Inside an institute ──────────────────────────────────────────────────────────────────────


def gate(request: Request, person: Person) -> str:
    """What still stands between this person and the institute (FR-013)."""
    if not person.is_head:
        return "open"
    if not reaches(_user(request)):
        return "telegram"
    return "open" if step.passed(request) else "code"


class InstituteView(SetuView):
    """Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409."""

    needs: dict[str, set[str]] = {}  # method → roles of which one is needed; none named: anybody
    behind_gate = True
    while_paused: set[str] = set()  # changes that work in a paused institute too
    person: Person
    institute: Institute

    def initial(self, request: Request, *args: Any, **kwargs: Any) -> None:
        super().initial(request, *args, **kwargs)
        places = Person.objects.held_by(_user(request)).select_related("user")
        person = places.filter(institute__slug=kwargs["slug"]).first()
        if person is None:
            raise Http404
        self.person, self.institute = person, person.institute
        method = str(request.method)
        if self.behind_gate:
            found = gate(request, person)
            if found != "open":
                raise Closed({"code": found})
        needed = self.needs.get(method)
        if needed and not needed & set(person.roles):
            raise Closed({"code": "role"})
        changes = method not in SAFE_METHODS and method not in self.while_paused
        if changes and not self.institute.is_open:
            raise Conflict({"code": "paused"})


HEAD = {Role.HEAD.value}


class InstituteDetailView(InstituteView):
    """The one address that answers before the gate, with the gate's name in it."""

    needs = {"PATCH": HEAD}
    behind_gate = False

    def _answer(self, institute: Institute, found: str) -> Response:
        details = ("city", "address", "phone", "teaches")
        body = {
            "slug": institute.slug,
            "name": institute.name,
            "status": institute.status,
            "reason": institute.reason,
            "roles": self.person.roles,
            "gate": found,
            **{name: getattr(institute, name) if found == "open" else None for name in details},
        }
        return Response(InstituteSerializer(body).data)

    @extend_schema(
        operation_id="setu_institutes_retrieve",
        tags=["setu"],
        responses={200: InstituteSerializer},
    )
    def get(self, request: Request, slug: str) -> Response:
        return self._answer(self.institute, gate(request, self.person))

    @extend_schema(
        operation_id="setu_institutes_update",
        tags=["setu"],
        request=DetailsSerializer,
        responses={200: InstituteSerializer},
    )
    def patch(self, request: Request, slug: str) -> Response:
        found = gate(request, self.person)
        if found != "open":
            raise Closed({"code": found})
        serializer = DetailsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        changed = services.change_details(self.institute, _user(request), serializer.validated_data)
        return self._answer(changed, "open")


def _name(user: User) -> str:
    return user.full_name or mask_address(user.email)


class PeopleView(InstituteView):
    @extend_schema(
        operation_id="setu_people_list",
        tags=["setu"],
        responses={200: PersonSerializer(many=True)},
    )
    def get(self, request: Request, slug: str) -> Response:
        people = Person.objects.of(self.institute).select_related("user")
        rows = [_person(person, self.person) for person in people]
        return Response(PersonSerializer(rows, many=True).data)


def _person(person: Person, reader: Person) -> dict[str, Any]:
    return {
        "id": person.pk,
        "name": _name(person.user),
        "email": person.user.email if reader.is_head else None,
        "roles": person.roles,
        "since": person.created_at,
        "me": person.pk == reader.pk,
    }


class PersonView(InstituteView):
    needs = {"PATCH": HEAD}
    while_paused = {"DELETE"}

    def _person(self, pk: int) -> Person:
        people = Person.objects.of(self.institute).select_related("user", "institute")
        person = people.filter(pk=pk).first()
        if person is None:
            raise Http404
        return person

    @extend_schema(
        operation_id="setu_people_update",
        tags=["setu"],
        request=RolesSerializer,
        responses={200: PersonSerializer, 409: OpenApiResponse(description="last_head")},
    )
    def patch(self, request: Request, slug: str, pk: int) -> Response:
        person = self._person(pk)
        serializer = RolesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            person = services.change_roles(
                person, _user(request), serializer.validated_data["roles"]
            )
        except services.Refused as error:
            raise _conflict(error) from None
        return Response(PersonSerializer(_person(person, self.person)).data)

    @extend_schema(
        operation_id="setu_people_destroy",
        tags=["setu"],
        responses={204: None, 409: OpenApiResponse(description="last_head")},
    )
    def delete(self, request: Request, slug: str, pk: int) -> Response:
        """A head takes somebody out; anybody can leave, in a paused institute too."""
        person = self._person(pk)
        if person.pk != self.person.pk:
            if not self.person.is_head:
                raise Closed({"code": "role"})
            if not self.institute.is_open:
                raise Conflict({"code": "paused"})
        try:
            services.remove(person, _user(request))
        except services.Refused as error:
            raise _conflict(error) from None
        return Response(status=status.HTTP_204_NO_CONTENT)


class InvitesView(InstituteView):
    needs = {"GET": HEAD, "POST": HEAD}

    @extend_schema(
        operation_id="setu_invites_list",
        tags=["setu"],
        responses={200: InviteSerializer(many=True)},
    )
    def get(self, request: Request, slug: str) -> Response:
        rows = Invite.objects.of(self.institute).usable()
        return Response(InviteSerializer(rows, many=True).data)

    @extend_schema(
        operation_id="setu_invites_create",
        tags=["setu"],
        request=InviteRequestSerializer,
        responses={201: NewInviteSerializer},
    )
    def post(self, request: Request, slug: str) -> Response:
        serializer = InviteRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        asked = serializer.validated_data
        user = _user(request)
        row, token = services.invite(self.institute, user, asked["name"], asked["roles"])
        body = {
            "id": row.pk,
            "name": row.name,
            "roles": row.roles,
            "expires_at": row.expires_at,
            "url": invite_url(token, user.preferred_language),
        }
        return Response(NewInviteSerializer(body).data, status=status.HTTP_201_CREATED)


def invite_url(token: str, language: str) -> str:
    return site_url(addresses.invite(token), language)


class InviteDetailView(InstituteView):
    needs = {"DELETE": HEAD}

    @extend_schema(operation_id="setu_invites_destroy", tags=["setu"], responses={204: None})
    def delete(self, request: Request, slug: str, pk: int) -> Response:
        rows = Invite.objects.of(self.institute).select_related("institute")
        row = rows.filter(pk=pk).first()
        if row is None:
            raise Http404
        services.withdraw(row, _user(request))
        return Response(status=status.HTTP_204_NO_CONTENT)


class RecordsView(InstituteView):
    needs = {"GET": HEAD}

    @extend_schema(
        operation_id="setu_records_list",
        tags=["setu"],
        responses={200: RecordSerializer(many=True)},
    )
    def get(self, request: Request, slug: str) -> Response:
        found = Record.objects.of(self.institute).select_related("actor", "subject")
        rows = [
            {
                "action": row.action,
                "actor": _name(row.actor) if row.actor else None,
                "subject": _name(row.subject) if row.subject else None,
                "detail": row.detail,
                "at": row.created_at,
            }
            for row in found[:RECORDS_SHOWN]
        ]
        return Response(RecordSerializer(rows, many=True).data)


# ── The person with the link ─────────────────────────────────────────────────────────────────


class InvitationView(SetuView):
    @extend_schema(
        operation_id="setu_invitation_retrieve",
        tags=["setu"],
        responses={
            200: InvitationSerializer,
            404: OpenApiResponse(description="Used, expired or wrong"),
        },
    )
    def get(self, request: Request, token: str) -> Response:
        row = services.open_invite(token)
        if row is None:
            raise Http404
        body = {"institute": row.institute.name, "city": row.institute.city, "roles": row.roles}
        return Response(InvitationSerializer(body).data)

    @extend_schema(
        operation_id="setu_invitation_accept",
        tags=["setu"],
        request=None,
        responses={
            200: AcceptedSerializer,
            404: OpenApiResponse(description="Used, expired or wrong"),
        },
    )
    def post(self, request: Request, token: str) -> Response:
        try:
            person = services.accept(token, _user(request))
        except services.Refused:
            raise Http404 from None
        return Response(AcceptedSerializer({"slug": person.institute.slug}).data)
