import { Copy, HeartHandshake, QrCode, Smartphone } from "lucide-react";
import { useTranslations } from "next-intl";
import type { Schemas } from "@moc/api-client";
import { Link } from "@/i18n/navigation";
import { formatRupees } from "@/lib/money";
import { qrPath } from "@/lib/qr";
import type { BlockProps } from "./types";

type Upi = Schemas["UpiPayload"];

const APP_NAMES: Record<Exclude<Schemas["UpiApp"]["id"], "other">, string> = {
  gpay: "Google Pay",
  phonepe: "PhonePe",
  paytm: "Paytm",
};

const BUTTON =
  "inline-flex min-h-12 items-center justify-center gap-2 rounded-md px-5 font-semibold focus-visible:outline-2 focus-visible:outline-offset-2";
const PRIMARY = `${BUTTON} bg-accent text-on-accent shadow-sm hover:opacity-90`;
const SECONDARY = `${BUTTON} border border-border bg-surface text-text hover:bg-surface-2`;

/**
 * Pay controls for touch devices (research R3, R4): one generic `upi://` button (Android shows its app
 * chooser). On iOS the shell script (`data-enhance="upi"`) swaps it for one button per app. Without the
 * script the generic button still works. Mouse devices don't see these (`touch:` variant).
 */
function PayControls({ upi }: { upi: Upi }) {
  const t = useTranslations("blocks.upi");
  return (
    <div className="hidden touch:block">
      <div data-upi-generic="" suppressHydrationWarning>
        <a href={upi.link} className={`${PRIMARY} w-full sm:w-auto`}>
          <Smartphone aria-hidden="true" className="size-5" />
          {t("pay")}
        </a>
      </div>
      <ul data-upi-ios="" hidden suppressHydrationWarning className="grid gap-2 sm:grid-cols-2">
        {upi.apps.map((app) => (
          <li key={app.id}>
            <a href={app.link} className={`${app.id === "other" ? SECONDARY : PRIMARY} w-full`}>
              {app.id === "other" ? t("otherApp") : t("payWith", { app: APP_NAMES[app.id] })}
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}

/**
 * The compact strip's pay link (slice 016 FR-015): one button everywhere, so the strip stays no taller than a
 * course card. On iOS the shell script swaps in a link to `/donate`, whose full card lists the per-app buttons.
 */
function CompactPay({ upi, donateHref }: { upi: Upi; donateHref: string }) {
  const t = useTranslations("blocks.upi");
  const label = (
    <>
      <Smartphone aria-hidden="true" className="size-5" />
      {t("pay")}
    </>
  );
  return (
    <div className="hidden touch:block">
      <div data-upi-generic="" suppressHydrationWarning>
        <a href={upi.link} className={`${PRIMARY} w-full sm:w-auto`}>
          {label}
        </a>
      </div>
      <div data-upi-ios="" hidden suppressHydrationWarning>
        <Link href={donateHref} prefetch={false} className={`${PRIMARY} w-full sm:w-auto`}>
          {label}
        </Link>
      </div>
    </div>
  );
}

/** The UPI ID with a copy button wired by the shell script's `copy` handler (research R6). */
function UpiId({ upi }: { upi: Upi }) {
  const t = useTranslations("blocks.upi");
  return (
    <div
      data-enhance="copy"
      data-copied={t("copied")}
      className="flex flex-wrap items-center gap-x-3 gap-y-2 rounded-md border border-border bg-surface-2 px-4 py-3"
    >
      <span className="text-sm text-muted">{t("upiId")}</span>
      <code className="font-mono text-base font-semibold break-all text-text select-all">{upi.vpa}</code>
      <span className="ms-auto flex items-center gap-3">
        <span data-status="" suppressHydrationWarning aria-live="polite" className="text-sm text-success" />
        <button
          type="button"
          data-copy=""
          hidden
          suppressHydrationWarning
          className="inline-flex min-h-11 items-center gap-1.5 rounded-md px-3 font-medium text-text hover:bg-surface"
        >
          <Copy aria-hidden="true" className="size-4" />
          {t("copy")}
        </button>
      </span>
    </div>
  );
}

/**
 * The QR (research R4, R5): drawn on the server from `qr_text` (never an amount), dark on a fixed white
 * square in every theme — QR readers need dark-on-light with a quiet zone, so this is the one place a
 * literal white surface is right. Collapsed behind "Show QR code" on touch devices; shown open on
 * mouse devices where the browser can style `::details-content` (globals.css `.upi-qr`).
 */
function Qr({ upi }: { upi: Upi }) {
  const t = useTranslations("blocks.upi");
  const qr = qrPath(upi.qr_text);
  return (
    <details className="upi-qr group">
      <summary className="inline-flex min-h-11 cursor-pointer items-center gap-2 font-semibold text-text">
        <QrCode aria-hidden="true" className="size-5" />
        {t("showQr")}
      </summary>
      <figure className="mt-3 flex flex-col items-center gap-2">
        <div className="rounded-lg border border-border bg-white p-1 shadow-sm">
          <svg
            role="img"
            aria-label={t("qrAlt", { payee: upi.payee_name })}
            viewBox={`0 0 ${qr.size} ${qr.size}`}
            width={220}
            height={220}
            shapeRendering="crispEdges"
            className="block size-[220px]"
          >
            <rect width={qr.size} height={qr.size} fill="#fff" />
            <path d={qr.path} fill="#000" />
          </svg>
        </div>
        <figcaption className="text-sm text-muted">{t("scan")}</figcaption>
      </figure>
    </details>
  );
}

function Amounts({ amounts }: { amounts: BlockProps<"upi_donation">["value"]["amounts"] }) {
  const t = useTranslations("blocks.upi");
  if (!amounts.length) return null;
  const linked = amounts.some((amount) => amount.link);
  return (
    <div>
      <p className="text-sm font-semibold text-text">{t("suggested")}</p>
      <ul className="mt-2 flex flex-wrap gap-2">
        {amounts.map(({ rupees, link }) => (
          <li key={rupees}>
            {link ? (
              <a
                href={link}
                aria-label={t("payAmount", { amount: formatRupees(rupees) })}
                className="inline-flex min-h-11 items-center rounded-full border border-accent px-4 font-semibold text-text hover:bg-accent-soft"
              >
                {formatRupees(rupees)}
              </a>
            ) : (
              <span className="inline-flex min-h-11 items-center rounded-full border border-border bg-surface-2 px-4 font-semibold text-text">
                {formatRupees(rupees)}
              </span>
            )}
          </li>
        ))}
      </ul>
      {!linked && <p className="mt-2 text-sm text-muted">{t("amountHint")}</p>}
    </div>
  );
}

/**
 * #24 UPI donation card (slice 009, contracts/blocks.md). A server component with no client code:
 * links, QR and copy are plain HTML; the shell script only swaps the iOS buttons and keeps UTM on the
 * "I donated" link. `upi` is null when no UPI ID is set in Site settings.
 */
export function UpiDonation({ value, preview, locale }: BlockProps<"upi_donation">) {
  const t = useTranslations("blocks.upi");
  const { upi } = value;

  if (value.variant === "compact") {
    return (
      <div
        data-testid="upi-compact"
        data-enhance={upi ? "upi" : undefined}
        className="flex flex-col gap-5 rounded-xl border border-border bg-surface p-6 text-text shadow-sm md:flex-row md:items-center md:justify-between md:p-8"
      >
        <div className="flex max-w-2xl gap-4">
          <HeartHandshake aria-hidden="true" className="mt-1 size-7 shrink-0 text-accent" />
          <div>
            {value.heading && <h2 className="text-xl font-bold text-text md:text-2xl">{value.heading}</h2>}
            {value.appeal && <p className="mt-2 text-muted">{value.appeal}</p>}
          </div>
        </div>
        <div className="flex shrink-0 flex-col gap-3 sm:flex-row sm:items-center">
          {upi && <CompactPay upi={upi} donateHref={value.donate_href} />}
          <Link href={value.donate_href} prefetch={false} className={SECONDARY}>
            {t("waysToGive")}
          </Link>
        </div>
      </div>
    );
  }

  if (!upi) {
    return preview ? (
      <p role="note" className="rounded-md border border-warning/40 bg-warning/10 px-4 py-3 text-sm text-text">
        {t("missing")}
      </p>
    ) : null;
  }

  return (
    <div
      data-testid="upi-card"
      data-enhance="upi"
      className="grid gap-8 rounded-xl border border-border bg-surface p-6 text-text shadow-md md:p-10 no-touch:md:grid-cols-[1fr_auto]"
    >
      <div className="flex flex-col gap-6">
        <div>
          {value.heading && <h2 className="text-2xl font-bold text-text md:text-3xl">{value.heading}</h2>}
          {value.appeal && <p className="mt-3 text-lg text-muted">{value.appeal}</p>}
        </div>
        <Amounts amounts={value.amounts} />
        <PayControls upi={upi} />
        <UpiId upi={upi} />
        <p className="hidden text-sm text-muted touch:block">{t("noApp")}</p>
        <p>
          {/* a plain link: the shell script adds the visit's utm_* to its href, which a client-side
              <Link> would ignore (it navigates to its own href prop) */}
          <a
            href={`${locale === "hi" ? "/hi" : ""}${value.tell_us_href}`}
            data-keep-utm=""
            suppressHydrationWarning
            className="font-semibold text-text underline underline-offset-4"
          >
            {t("tellUs")}
          </a>
        </p>
      </div>
      <Qr upi={upi} />
    </div>
  );
}
