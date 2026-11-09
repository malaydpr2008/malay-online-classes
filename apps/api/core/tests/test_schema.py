"""The generated OpenAPI schema matches specs/000-foundation/contracts/health.openapi.yaml."""

import pytest
from drf_spectacular.generators import SchemaGenerator
from drf_spectacular.validation import validate_schema
from rest_framework.test import APIClient


@pytest.fixture(scope="module")
def schema():
    return SchemaGenerator().get_schema(request=None, public=True)


def _resolve(schema, ref_or_obj):
    if "allOf" in ref_or_obj and len(ref_or_obj["allOf"]) == 1:  # read-only wrappers
        ref_or_obj = ref_or_obj["allOf"][0]
    if "$ref" in ref_or_obj:
        name = ref_or_obj["$ref"].rsplit("/", 1)[-1]
        return schema["components"]["schemas"][name]
    return ref_or_obj


def _operations(schema):
    return {
        op["operationId"]: (path, method, op)
        for path, methods in schema["paths"].items()
        for method, op in methods.items()
    }


def test_schema_is_valid_openapi(schema):
    validate_schema(schema)  # raises on an invalid document
    assert schema["openapi"].startswith("3.")
    assert schema["info"]["version"] == "1.0.0"


def test_health_operations_exist_with_contract_paths(schema):
    ops = _operations(schema)
    assert ops["health_readiness"][:2] == ("/api/v1/health/", "get")
    assert ops["health_liveness"][:2] == ("/api/v1/health/live/", "get")


def test_internal_hook_is_not_in_the_public_schema(schema):
    assert not any("internal" in path for path in schema["paths"])


def test_readiness_responses_use_service_status(schema):
    _, _, op = _operations(schema)["health_readiness"]
    assert set(op["responses"]) == {"200", "503"}
    for code in ("200", "503"):
        media = op["responses"][code]["content"]["application/json"]["schema"]
        assert media == {"$ref": "#/components/schemas/ServiceStatus"}


def test_service_status_shape_matches_contract(schema):
    status = schema["components"]["schemas"]["ServiceStatus"]
    assert set(status["required"]) == {"status", "version", "time", "checks"}
    assert _resolve(schema, status["properties"]["status"])["enum"] == ["ok", "degraded", "down"]
    assert status["properties"]["time"]["format"] == "date-time"

    checks = _resolve(schema, status["properties"]["checks"])
    assert set(checks["required"]) == {"database", "cache", "worker"}

    check = _resolve(schema, checks["properties"]["database"])
    assert set(check["required"]) == {"status", "latency_ms"}
    assert _resolve(schema, check["properties"]["status"])["enum"] == ["ok", "fail"]
    assert check["properties"]["latency_ms"]["type"] == "integer"
    assert "detail" in check["properties"]


def test_liveness_response_shape(schema):
    _, _, op = _operations(schema)["health_liveness"]
    body = _resolve(schema, op["responses"]["200"]["content"]["application/json"]["schema"])
    assert body["required"] == ["status"]
    assert _resolve(schema, body["properties"]["status"])["enum"] == ["ok"]


def test_health_endpoints_need_no_auth_in_schema(schema):
    for op_id in ("health_readiness", "health_liveness"):
        _, _, op = _operations(schema)[op_id]
        assert op.get("security") in ([], [{}], None) or {} in op["security"]


def test_schema_endpoint_serves_yaml():
    response = APIClient().get("/api/schema/")
    assert response.status_code == 200
    assert b"health_readiness" in response.content


def test_me_operations_match_contract(schema):
    ops = _operations(schema)
    assert ops["me_retrieve"][:2] == ("/api/v1/me/", "get")
    assert ops["me_partial_update"][:2] == ("/api/v1/me/", "patch")
    assert ops["me_avatar_update"][:2] == ("/api/v1/me/avatar/", "put")
    assert ops["me_avatar_destroy"][:2] == ("/api/v1/me/avatar/", "delete")
    me = schema["components"]["schemas"]["Me"]
    assert set(me["required"]) >= {"id", "email", "preferred_language", "roles", "mfa_enabled"}
    lang = _resolve(schema, me["properties"]["preferred_language"])
    assert lang["enum"] == ["en", "hi"]


def test_sharing_operations_match_contract(schema):
    """specs/008-sharing-seo/contracts/sharing-api.md."""
    ops = _operations(schema)
    assert ops["share_events_create"][:2] == ("/api/v1/share-events/", "post")
    assert ops["seo_sitemap"][:2] == ("/api/v1/seo/sitemap/", "get")
    assert ops["seo_sitemap_section"][:2] == ("/api/v1/seo/sitemap/{section}/", "get")
    request = _resolve(
        schema,
        ops["share_events_create"][2]["requestBody"]["content"]["application/json"]["schema"],
    )
    assert set(request["required"]) == {"kind", "key", "channel", "language"}
    assert _resolve(schema, request["properties"]["channel"])["enum"] == [
        "whatsapp",
        "facebook",
        "copy",
        "native",
    ]
    assert "embed_url" in schema["components"]["schemas"]["Playable"]["required"]
