import { getTranslations } from "next-intl/server";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import type { CmsPage } from "@/lib/cms";
import { getCentre } from "@/lib/institute-centre";
import { INSTITUTE_ROOT, institutePaths } from "@/lib/setu-paths";

type Door = { href: string; label: string };

/** The live gallery's path: the gallery page itself, or the one the institute page's gallery block links to. */
function galleryOf(page: CmsPage, path: string): string | null {
  if (page.page_type === "institute_gallery") return path;
  for (const block of page.body) {
    if (block.type === "institute_gallery" && block.value.gallery_href) return block.value.gallery_href;
  }
  return null;
}

/**
 * The section bar of Shreeji Tutorials (026b FR-004): its own pages in one short row under the header, instead of
 * a site-wide second menu. It wraps onto two lines on a phone (no sideways scrolling, as 026a). Server markup only;
 * Register shows while the brand's centre takes registrations, the gallery once it is live.
 */
export async function InstituteSectionBar({ page, path, locale }: { page: CmsPage; path: string; locale: Locale }) {
  const [t, centre] = await Promise.all([getTranslations({ locale, namespace: "institute.bar" }), getCentre()]);
  const gallery = galleryOf(page, path);
  const doors: Door[] = [
    { href: INSTITUTE_ROOT, label: t("about") },
    ...(gallery ? [{ href: gallery, label: t("gallery") }] : []),
    ...(centre?.registration_open ? [{ href: institutePaths.register(), label: t("register") }] : []),
    { href: institutePaths.work(), label: t("mine") },
  ];
  return (
    <nav aria-label={t("label")} className="border-b border-border bg-surface" data-section-bar="institute">
      <ul className="mx-auto flex max-w-6xl flex-wrap gap-x-1 gap-y-0 px-2 py-1 sm:px-4">
        {doors.map((door) => {
          const current = door.href === path;
          return (
            <li key={door.href}>
              <Link
                href={door.href}
                prefetch={false}
                aria-current={current ? "page" : undefined}
                className={`flex min-h-11 items-center rounded-md px-3 text-base font-medium ${
                  current ? "text-text underline decoration-2 underline-offset-8" : "text-muted hover:text-text"
                }`}
              >
                {door.label}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
