import { Clock, MapPin, MessageCircle, Navigation, Phone } from "lucide-react";
import { useTranslations } from "next-intl";
import { buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { SectionHeading } from "@/components/ui/section-heading";
import { formatHours } from "@/lib/hours";
import type { BlockProps } from "./types";

// full width on small phones so each button is an easy target (contracts/blocks.md § #28)
const action = "w-full min-[400px]:w-auto";

/**
 * #28 Contact & map — the partner institute's address, hours, WhatsApp, call and directions, all from
 * Settings → Partner institute via the API (slice 017 FR-012, FR-014). "Get directions" is a link to
 * Google Maps: nothing is embedded and no map service is contacted (research R3). Server-only.
 */
export function ContactMap({ value, locale }: BlockProps<"contact_map">) {
  const t = useTranslations("blocks.contactMap");
  const tFooter = useTranslations("footer");
  const institute = value.institute;
  if (!institute) return null;
  const hours = value.show_hours && institute.hours ? formatHours(institute.hours, locale, tFooter("everyDay")) : null;
  const directions = value.show_directions ? institute.directions_href : null;
  return (
    <div data-ui="contact-map">
      <SectionHeading title={value.heading || t("visitUs")} className="mb-6" />
      <div className={cardClasses({ className: "space-y-6 p-6 md:p-8" })}>
        <p className="text-xl font-semibold text-text">{institute.name}</p>
        <dl className="grid gap-4 text-base md:grid-cols-2">
          {institute.address && (
            <div className="flex gap-3">
              <MapPin aria-hidden="true" className="mt-0.5 size-5 shrink-0 text-muted" />
              <div>
                <dt className="text-sm font-semibold text-muted">{t("address")}</dt>
                <dd>
                  <address className="whitespace-pre-line text-text not-italic">{institute.address}</address>
                </dd>
              </div>
            </div>
          )}
          {hours && (
            <div className="flex gap-3">
              <Clock aria-hidden="true" className="mt-0.5 size-5 shrink-0 text-muted" />
              <div>
                <dt className="text-sm font-semibold text-muted">{t("hours")}</dt>
                <dd className="text-text">{hours}</dd>
              </div>
            </div>
          )}
        </dl>
        {(institute.whatsapp_href || institute.tel_href || directions) && (
          <div className="flex flex-wrap gap-3">
            {institute.whatsapp_href && (
              <a
                href={institute.whatsapp_href}
                rel="noopener noreferrer"
                className={buttonClasses({ variant: "accent", size: "lg", className: action })}
              >
                <MessageCircle aria-hidden="true" className="size-5" />
                {t("whatsapp")}
              </a>
            )}
            {institute.tel_href && (
              <a
                href={institute.tel_href}
                className={buttonClasses({ variant: "outline", size: "lg", className: action })}
              >
                <Phone aria-hidden="true" className="size-5" />
                {t("call")}
              </a>
            )}
            {directions && (
              <a
                href={directions}
                target="_blank"
                rel="noopener noreferrer"
                className={buttonClasses({ variant: "outline", size: "lg", className: action })}
              >
                <Navigation aria-hidden="true" className="size-5" />
                {t("directions")}
                <span className="sr-only"> {t("newTab")}</span>
              </a>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
