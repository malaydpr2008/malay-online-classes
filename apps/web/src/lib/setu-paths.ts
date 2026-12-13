/**
 * Addresses of the institute service, which carries the Shreeji Tutorials name and lives under /institute (slice 026c,
 * specs/026c-shreeji-tutorials/contracts/addresses.md). The one place the web writes one; `apps/api/setu/addresses.py`
 * mirrors it. Paths without the language: `Link` from `@/i18n/navigation` adds it.
 */

export const INSTITUTE_ROOT = "/institute";

export const institutePaths = {
  /** `/institute/work` (my institutes), `/institute/work/{slug}` and its parts. */
  work(slug = "", part = ""): string {
    let path = `${INSTITUTE_ROOT}/work`;
    if (slug) path += `/${slug}`;
    if (part) path += `/${part.replace(/^\/+|\/+$/g, "")}`;
    return path;
  },
  /** An institute's public page; the brand page itself for Shreeji Tutorials' own centre. */
  public(slug: string, brandCentre = false): string {
    return brandCentre ? INSTITUTE_ROOT : `${INSTITUTE_ROOT}/${slug}`;
  },
  register: (): string => `${INSTITUTE_ROOT}/register`,
  join: (code = ""): string => (code ? `${INSTITUTE_ROOT}/join/${code}` : `${INSTITUTE_ROOT}/join`),
  invite: (token: string): string => `${INSTITUTE_ROOT}/invite/${token}`,
  apply: (slug = ""): string => (slug ? `${INSTITUTE_ROOT}/apply/${slug}` : `${INSTITUTE_ROOT}/apply`),
  my: (id: number | string): string => `${INSTITUTE_ROOT}/my/${id}`,
  forInstitutes: (): string => `${INSTITUTE_ROOT}/for-institutes`,
};
