import type { Schemas } from "@moc/api-client";
import type { ReactNode } from "react";
import { BUTTON_ICONS, TRAILING_ICONS } from "@/blocks/icons";
import { type ButtonVariant, buttonClasses } from "@/components/ui/button";
import { Link } from "@/i18n/navigation";
import type { CmsLinkData } from "@/lib/cms";

/** A CMS link: internal paths get the current language prefix; external URLs open normally. */
export function CmsLink({
  link,
  className,
  children,
}: {
  link: CmsLinkData;
  className?: string;
  children?: ReactNode;
}) {
  if (link.external) {
    return (
      <a href={link.href} rel="noopener noreferrer" className={className}>
        {children ?? link.label}
      </a>
    );
  }
  return (
    <Link href={link.href} className={className}>
      {children ?? link.label}
    </Link>
  );
}

// editor button styles → kit variants (slice 018a, research R8)
const VARIANT: Record<Schemas["Cta"]["style"], ButtonVariant> = {
  solid: "accent",
  outline: "outline",
  ghost: "ghost",
  link: "link",
};

/** A CMS button (hero, CTA banner, image + text, button row): style, size and an optional icon chosen by the editor. */
export function CtaButton({ cta }: { cta: Schemas["Cta"] }) {
  const Icon = cta.icon ? BUTTON_ICONS[cta.icon] : null;
  const icon = Icon && <Icon aria-hidden="true" className={cta.size === "sm" ? "size-4" : "size-5"} />;
  const trailing = cta.icon !== null && TRAILING_ICONS.has(cta.icon);
  return (
    <CmsLink link={cta.link} className={buttonClasses({ variant: VARIANT[cta.style], size: cta.size })}>
      {!trailing && icon}
      {cta.link.label}
      {trailing && icon}
    </CmsLink>
  );
}
