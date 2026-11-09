"""UPI payment links (slice 009 research R2, R3, R7). The only place a UPI URI is built.

NPCI's UPI linking spec: `upi://pay?pa=<VPA>&pn=<payee>&cu=INR&tn=<note>[&am=<amount>]`. Values are
percent-encoded (RFC 3986: spaces as %20, UTF-8 for Hindi); `@` stays literal in `pa`, as UPI apps
expect. The QR always encodes the link without an amount; amount links exist only when the Admin
turned prefilling on (many apps block prefilled amounts to personal UPI IDs).
"""

from __future__ import annotations

from typing import Any, TypedDict
from urllib.parse import quote

DEFAULT_PAYEE = "Malay Online Classes"

# iOS has no chooser for `upi://`: one link per common app (+ the generic link). Checked on a real
# iPhone at wrap-up (R14); a changed scheme is fixed here only.
IOS_APPS: list[tuple[str, str]] = [
    ("gpay", "gpay://upi/pay"),
    ("phonepe", "phonepe://pay"),
    ("paytm", "paytmmp://pay"),
]


class UpiApp(TypedDict):
    id: str
    link: str


class UpiPayload(TypedDict):
    vpa: str
    payee_name: str
    link: str
    qr_text: str
    prefill_amounts: bool
    apps: list[UpiApp]


class AmountOption(TypedDict):
    rupees: int
    link: str | None


def _query(vpa: str, payee: str, note: str) -> str:
    parts = [f"pa={quote(vpa, safe='@')}", f"pn={quote(payee, safe='')}", "cu=INR"]
    if note:
        parts.append(f"tn={quote(note, safe='')}")
    return "&".join(parts)


def upi_payload(settings: Any) -> UpiPayload | None:
    """The payload for `SiteSettings` (or anything with the same fields); None without a UPI ID."""
    vpa = (settings.upi_vpa or "").strip()
    if not vpa:
        return None
    payee = (settings.upi_payee_name or "").strip() or DEFAULT_PAYEE
    note = (settings.upi_note or "").strip()
    query = _query(vpa, payee, note)
    link = f"upi://pay?{query}"
    apps: list[UpiApp] = [{"id": app, "link": f"{base}?{query}"} for app, base in IOS_APPS]
    apps.append({"id": "other", "link": link})
    return {
        "vpa": vpa,
        "payee_name": payee,
        "link": link,
        "qr_text": link,
        "prefill_amounts": bool(settings.upi_prefill_amounts),
        "apps": apps,
    }


def amount_options(payload: UpiPayload | None, amounts: list[int]) -> list[AmountOption]:
    """Suggested amounts: links with `am=` when prefilling is on, otherwise plain hints."""
    prefill = bool(payload and payload["prefill_amounts"])
    return [
        {
            "rupees": rupees,
            "link": f"{payload['link']}&am={rupees}.00" if prefill and payload else None,
        }
        for rupees in amounts
    ]


def site_payload() -> UpiPayload | None:
    from cms.models import SiteSettings

    return upi_payload(SiteSettings.load())
