import type { Schemas } from "@moc/api-client";
import { ArrowRight } from "lucide-react";
import type { ReactNode } from "react";
import { type ButtonSize, buttonClasses } from "@/components/ui/button";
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

/** A CMS button (hero, CTA banner): primary = saffron accent with an arrow, secondary = outline. */
export function CtaButton({ cta, size = "lg" }: { cta: Schemas["Cta"]; size?: ButtonSize }) {
  const primary = cta.style === "primary";
  return (
    <CmsLink link={cta.link} className={buttonClasses({ variant: primary ? "accent" : "outline", size })}>
      {cta.link.label}
      {primary && <ArrowRight aria-hidden="true" className="size-5" />}
    </CmsLink>
  );
}
