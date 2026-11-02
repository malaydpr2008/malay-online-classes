import { render, screen } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import { afterEach, describe, expect, it, vi } from "vitest";
import en from "../../messages/en.json";

const GET = vi.fn();
vi.mock("@/lib/api", () => ({ browserApi: () => ({ GET }) }));

const { DevStatus } = await import("@/components/shell/DevStatus");

function renderStatus() {
  return render(
    <NextIntlClientProvider locale="en" messages={en} timeZone="Asia/Kolkata">
      <DevStatus intervalMs={60_000} />
    </NextIntlClientProvider>,
  );
}

const body = (status: string) => ({
  status,
  version: "test",
  time: "2026-11-02T00:00:00Z",
  checks: {},
});

describe("DevStatus", () => {
  afterEach(() => {
    GET.mockReset();
    vi.unstubAllEnvs();
    vi.resetModules();
  });

  it("calls the health endpoint through the generated client", async () => {
    GET.mockResolvedValue({ data: body("ok"), error: undefined });
    renderStatus();
    await screen.findByText(en.footer.devStatus.ok);
    expect(GET).toHaveBeenCalledWith("/api/v1/health/");
  });

  it.each([
    ["ok", { data: body("ok"), error: undefined }, en.footer.devStatus.ok],
    ["degraded", { data: undefined, error: body("degraded") }, en.footer.devStatus.degraded],
    ["down", { data: undefined, error: body("down") }, en.footer.devStatus.down],
  ])("shows the %s state", async (state, result, label) => {
    GET.mockResolvedValue(result);
    renderStatus();
    const badge = await screen.findByText(label);
    expect(badge.closest("[data-state]")).toHaveAttribute("data-state", state);
  });

  it("shows 'unavailable' when the API cannot be reached", async () => {
    GET.mockRejectedValue(new TypeError("Failed to fetch"));
    renderStatus();
    const badge = await screen.findByText(en.footer.devStatus.unavailable);
    expect(badge.closest("[data-state]")).toHaveAttribute("data-state", "unavailable");
  });

  it("is announced politely to screen readers", async () => {
    GET.mockResolvedValue({ data: body("ok"), error: undefined });
    renderStatus();
    expect(await screen.findByRole("status")).toHaveTextContent(en.footer.devStatus.ok);
  });
});

describe("DevStatusOff (production stand-in)", () => {
  it("renders nothing and never calls the API", async () => {
    const { DevStatus: Off } = await import("@/components/shell/DevStatusOff");
    const { container } = render(<Off />);
    expect(container).toBeEmptyDOMElement();
    expect(GET).not.toHaveBeenCalled();
  });
});
