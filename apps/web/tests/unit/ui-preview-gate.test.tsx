// Slice 016a US1: /dev/ui exists only in builds with dev routes (dev and the CI stack), never in production.
import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({
  notFound: () => {
    throw new Error("NEXT_NOT_FOUND");
  },
}));
// the page shows CMS buttons (slice 018a), whose locale-aware links need a router
vi.mock("@/i18n/navigation", () => ({ Link: () => null }));
vi.mock("next-intl/server", () => ({
  setRequestLocale: () => undefined,
  getTranslations: async () => (k: string) => k,
}));

const { default: DesignSystemPage } = await import("@/app/[locale]/(site)/dev/ui/page");

describe("/dev/ui gate", () => {
  afterEach(() => vi.unstubAllEnvs());

  it("is not found without dev routes", async () => {
    vi.stubEnv("NEXT_PUBLIC_DEV_ROUTES", "");
    await expect(DesignSystemPage({ params: Promise.resolve({ locale: "en" }) })).rejects.toThrow("NEXT_NOT_FOUND");
  });

  it("renders with dev routes", async () => {
    vi.stubEnv("NEXT_PUBLIC_DEV_ROUTES", "true");
    await expect(DesignSystemPage({ params: Promise.resolve({ locale: "en" }) })).resolves.toBeTruthy();
  });
});
