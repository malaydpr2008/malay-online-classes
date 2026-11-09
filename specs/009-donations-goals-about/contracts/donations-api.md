# Contract: Donations API (Slice 009)

All under `/api/v1/`, documented by drf-spectacular, client regenerated with `just gen-client`.

## `POST /api/v1/donations/intents/` — report a donation

- Auth: anyone (`AllowAny`); browser session CSRF applies when signed in. Throttle scope `donation` = `5/hour`.
- Request (all optional):

```json
{ "amount": "500", "name": "Asha", "message": "Thank you!", "show_on_wall": true,
  "utm_source": "whatsapp", "utm_medium": "share", "utm_campaign": "donate", "website": "" }
```

  `amount`: decimal string or number in rupees, > 0, ≤ 1000000, ≤ 2 decimals. `website` is the bot trap.
- Responses:
  - `201 {"ok": true}` — saved. (No id: the Donor can't read or change it later.)
  - `400 {"code": "invalid", "fields": {"amount": ["…"]}}` — field errors (messages localized by `Accept-Language`).
  - `400 {"code": "rejected"}` — bot trap filled; nothing saved.
  - `429` — throttled; the web shows "Please try again later."

## Site chrome (existing `GET /api/v1/cms/site/`) — changed

`settings.upi_vpa` stays; adds `settings.upi`: `UpiPayload | null` (null when no VPA).

```ts
type UpiPayload = {
  vpa: string; payee_name: string;
  link: string;                 // upi://pay?pa=…&pn=…&cu=INR&tn=…   (no amount)
  qr_text: string;              // === link
  prefill_amounts: boolean;
  apps: { id: "gpay" | "phonepe" | "paytm" | "other"; link: string }[];   // iOS list; "other" = link
};
```

## Blocks — API representations

See [blocks.md](blocks.md).

## Admin (not part of the public API)

`/cms-admin/snippets/donations/donationintent/` list, edit and bulk actions (R9); Admin and Super Admin only, staff 2FA
policy. See [permissions.md](permissions.md).
