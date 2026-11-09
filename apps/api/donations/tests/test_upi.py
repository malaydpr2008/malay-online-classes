"""Slice 009 FR-002, FR-006, research R2, R3, R7: the one UPI link builder."""

from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest

from donations import upi


def settings(**overrides):
    values = {
        "upi_vpa": "malay.classes@okaxis",
        "upi_payee_name": "Malay Online Classes",
        "upi_note": "Donation to Malay Online Classes",
        "upi_prefill_amounts": False,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def query(link: str) -> dict[str, list[str]]:
    return parse_qs(urlsplit(link).query)


def test_no_vpa_means_no_payload():
    assert upi.upi_payload(settings(upi_vpa="")) is None
    assert upi.upi_payload(settings(upi_vpa="   ")) is None


def test_generic_link_is_exact():
    payload = upi.upi_payload(settings())
    assert payload is not None
    assert payload["link"] == (
        "upi://pay?pa=malay.classes@okaxis&pn=Malay%20Online%20Classes&cu=INR"
        "&tn=Donation%20to%20Malay%20Online%20Classes"
    )
    assert payload["qr_text"] == payload["link"]
    assert payload["vpa"] == "malay.classes@okaxis"
    assert payload["payee_name"] == "Malay Online Classes"
    assert payload["prefill_amounts"] is False


def test_payee_falls_back_and_values_are_trimmed():
    payload = upi.upi_payload(settings(upi_vpa=" a.b-c_1@ybl ", upi_payee_name="  "))
    assert payload is not None
    assert payload["vpa"] == "a.b-c_1@ybl"
    assert query(payload["link"])["pn"] == ["Malay Online Classes"]
    assert query(payload["link"])["pa"] == ["a.b-c_1@ybl"]


def test_special_characters_and_hindi_are_encoded():
    payload = upi.upi_payload(settings(upi_payee_name="Rao & Sons", upi_note="Thanks, all"))
    assert payload is not None
    assert "pn=Rao%20%26%20Sons" in payload["link"]
    assert "&tn=Thanks%2C%20all" in payload["link"]
    hindi = upi.upi_payload(settings(upi_payee_name="मलय क्लासेस"))
    assert hindi is not None
    assert query(hindi["link"])["pn"] == ["मलय क्लासेस"]
    assert "%E0%A4" in hindi["link"]  # UTF-8, percent-encoded


def test_empty_note_is_left_out():
    payload = upi.upi_payload(settings(upi_note=""))
    assert payload is not None
    assert "tn=" not in payload["link"]


def test_ios_apps_share_the_query_and_never_carry_an_amount():
    payload = upi.upi_payload(settings(upi_prefill_amounts=True))
    assert payload is not None
    apps = {app["id"]: app["link"] for app in payload["apps"]}
    assert list(apps) == ["gpay", "phonepe", "paytm", "other"]
    generic_query = urlsplit(payload["link"]).query
    assert apps["gpay"] == f"gpay://upi/pay?{generic_query}"
    assert apps["phonepe"] == f"phonepe://pay?{generic_query}"
    assert apps["paytm"] == f"paytmmp://pay?{generic_query}"
    assert apps["other"] == payload["link"]
    assert all("am=" not in link for link in apps.values())


@pytest.mark.parametrize("prefill", [False, True])
def test_qr_never_has_an_amount(prefill):
    payload = upi.upi_payload(settings(upi_prefill_amounts=prefill))
    assert payload is not None
    assert "am=" not in payload["qr_text"]


def test_amount_links_follow_the_switch():
    off = upi.upi_payload(settings())
    assert off is not None
    assert upi.amount_options(off, [100, 500]) == [
        {"rupees": 100, "link": None},
        {"rupees": 500, "link": None},
    ]
    on = upi.upi_payload(settings(upi_prefill_amounts=True))
    assert on is not None
    options = upi.amount_options(on, [500])
    assert options[0]["rupees"] == 500
    assert options[0]["link"] == on["link"] + "&am=500.00"
    assert query(options[0]["link"])["cu"] == ["INR"]


def test_amount_options_without_payload_are_hints():
    assert upi.amount_options(None, [100]) == [{"rupees": 100, "link": None}]
