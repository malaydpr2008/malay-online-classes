import { MessageCircle } from "lucide-react";
import { useTranslations } from "next-intl";
import { buttonClasses } from "@/components/ui/button";

/**
 * The round WhatsApp button above the phone tab bar, on the institute pages only (slice 017 FR-013,
 * research R11). Server markup, no script. The spacer keeps the last section's buttons clear of it.
 */
export function InstituteWhatsApp({ href }: { href: string | null | undefined }) {
  const t = useTranslations("institute");
  if (!href) return null;
  return (
    <>
      <div aria-hidden="true" className="h-20 md:hidden" />
      <a
        href={href}
        rel="noopener noreferrer"
        aria-label={t("fab")}
        data-ui="institute-whatsapp"
        className={buttonClasses({
          variant: "accent",
          size: "icon",
          className:
            "fixed end-4 bottom-[calc(4rem+env(safe-area-inset-bottom)+1rem)] z-40 size-14 rounded-full shadow-lg md:hidden",
        })}
      >
        <MessageCircle aria-hidden="true" className="size-7" />
      </a>
    </>
  );
}
