// Slice 020: /me/telegram. No link without the tick; the page asks every 3 s while the link lives, rests while
// hidden and stops when there is nothing left to wait for (FR-004, FR-007).
import { act, fireEvent, render, screen } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { TelegramState } from "@/lib/me";
import en from "../../messages/en.json";

const api = {
  getTelegram: vi.fn(),
  newTelegramLink: vi.fn(),
  setTelegramUpdates: vi.fn(),
  disconnectTelegram: vi.fn(),
};
vi.mock("@/lib/me", () => ({
  getTelegram: () => api.getTelegram(),
  newTelegramLink: () => api.newTelegramLink(),
  setTelegramUpdates: (on: boolean) => api.setTelegramUpdates(on),
  disconnectTelegram: () => api.disconnectTelegram(),
  telegramGroups: async () => [], // its own test: telegram-groups.test.tsx
}));
vi.mock("@/i18n/navigation", () => ({
  Link: ({ href, children }: { href: string; children: React.ReactNode }) => <a href={href}>{children}</a>,
}));

const { TelegramConnect } = await import("@/components/account/TelegramConnect");
const t = en.me.telegram;
const URL_ = "https://t.me/MalayOnlineClassesBot?start=abc";

const none: TelegramState = {
  connected: false,
  name: null,
  username: null,
  updates: null,
  blocked: null,
  phone: null,
  linked_at: null,
};
const linked: TelegramState = {
  connected: true,
  name: "Priya",
  username: "priya_s",
  updates: true,
  blocked: false,
  phone: "not_shared",
  linked_at: "2026-12-10T10:00:00Z",
};

const pass = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms));
const hide = (hidden: boolean) =>
  act(async () => {
    Object.defineProperty(document, "hidden", { configurable: true, value: hidden });
    document.dispatchEvent(new Event("visibilitychange"));
  });

async function open() {
  render(
    <NextIntlClientProvider locale="en" messages={en}>
      <TelegramConnect />
    </NextIntlClientProvider>,
  );
  await pass(0);
}

async function tick() {
  fireEvent.click(screen.getByRole("checkbox"));
  await pass(0);
}

beforeEach(() => {
  vi.useFakeTimers();
  for (const mock of Object.values(api)) mock.mockReset();
  api.getTelegram.mockResolvedValue(none);
  api.newTelegramLink.mockImplementation(async () => ({
    status: 201,
    link: { url: URL_, expires_at: new Date(Date.now() + 15 * 60_000).toISOString() },
  }));
});

afterEach(() => {
  vi.useRealTimers();
  Object.defineProperty(document, "hidden", { configurable: true, value: false });
});

describe("TelegramConnect", () => {
  it("gives no link and asks nothing before the tick", async () => {
    await open();
    expect(screen.getByRole("button", { name: t.open })).toBeDisabled();
    await pass(30_000);
    expect(api.newTelegramLink).not.toHaveBeenCalled();
    expect(api.getTelegram).toHaveBeenCalledTimes(1);
    await tick();
    expect(screen.getByRole("link", { name: t.open })).toHaveAttribute("href", URL_);
    expect(screen.getByText(/@MalayOnlineClassesBot/)).toBeInTheDocument();
    await tick(); // the tick taken back: the link goes
    expect(screen.queryByRole("link", { name: t.open })).toBeNull();
  });

  it("shows the connection by itself, then the verified phone, then stops asking", async () => {
    await open();
    await tick();
    api.getTelegram.mockResolvedValue(linked);
    await pass(3_000);
    expect(screen.getByText("Connected as @priya_s")).toBeInTheDocument();
    expect(screen.getByText(t.phoneNotShared)).toBeInTheDocument();
    api.getTelegram.mockResolvedValue({ ...linked, phone: "verified" });
    await pass(3_000);
    expect(screen.getByText(t.phoneVerified)).toBeInTheDocument();
    const asked = api.getTelegram.mock.calls.length;
    await pass(30_000);
    expect(api.getTelegram).toHaveBeenCalledTimes(asked);
  });

  it("rests while the page is hidden and asks at once on return", async () => {
    await open();
    await tick();
    await hide(true);
    const asked = api.getTelegram.mock.calls.length;
    await pass(30_000);
    expect(api.getTelegram).toHaveBeenCalledTimes(asked);
    api.getTelegram.mockResolvedValue(linked);
    await hide(false);
    await pass(0);
    expect(screen.getByText("Connected as @priya_s")).toBeInTheDocument();
  });

  it("stops when the link expires and says so; a failed answer changes nothing", async () => {
    await open();
    await tick();
    api.getTelegram.mockResolvedValue(null);
    await pass(6_000);
    expect(screen.getByRole("link", { name: t.open })).toBeInTheDocument();
    await pass(15 * 60_000);
    expect(screen.getByText(t.expired)).toBeInTheDocument();
    expect(screen.getByRole("checkbox")).not.toBeChecked();
    const asked = api.getTelegram.mock.calls.length;
    await pass(30_000);
    expect(api.getTelegram).toHaveBeenCalledTimes(asked);
  });

  it("switches updates, and disconnects only after a second press", async () => {
    api.getTelegram.mockResolvedValue(linked);
    api.setTelegramUpdates.mockResolvedValue({ ...linked, updates: false });
    api.disconnectTelegram.mockResolvedValue(true);
    await open();
    fireEvent.click(screen.getByRole("switch"));
    await pass(0);
    expect(api.setTelegramUpdates).toHaveBeenCalledWith(false);
    expect(screen.getByRole("switch")).not.toBeChecked();

    fireEvent.click(screen.getByRole("button", { name: t.disconnect }));
    expect(api.disconnectTelegram).not.toHaveBeenCalled();
    api.getTelegram.mockResolvedValue(none);
    fireEvent.click(screen.getByRole("button", { name: t.disconnectConfirm }));
    await pass(0);
    expect(screen.getByText(t.disconnected)).toBeInTheDocument();
    expect(screen.getByRole("checkbox")).not.toBeChecked();
  });

  it("moves the switch at once and puts it back when the change is refused", async () => {
    api.getTelegram.mockResolvedValue(linked);
    let answer: (state: null) => void = () => {};
    api.setTelegramUpdates.mockReturnValue(new Promise((done) => (answer = done)));
    await open();
    fireEvent.click(screen.getByRole("switch"));
    expect(screen.getByRole("switch")).not.toBeChecked();
    answer(null);
    await pass(0);
    expect(screen.getByRole("switch")).toBeChecked();
    expect(screen.getByText(t.failed)).toBeInTheDocument();
  });

  it("explains a block, a mismatch, and Telegram not being offered", async () => {
    api.getTelegram.mockResolvedValue({ ...linked, blocked: true, phone: "mismatch" });
    await open();
    expect(screen.getByText(t.blockedTitle)).toBeInTheDocument();
    expect(screen.getByText(t.phoneMismatch)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: t.changePhone })).toHaveAttribute("href", "/me");
  });

  it("says when Telegram is not offered to this account", async () => {
    api.getTelegram.mockResolvedValue("unavailable");
    await open();
    expect(screen.getByText(t.unavailable)).toBeInTheDocument();
    expect(screen.queryByRole("checkbox")).toBeNull();
  });
});
