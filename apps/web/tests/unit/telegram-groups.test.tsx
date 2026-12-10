// Slice 021 US3: "Your groups" on /me/telegram. The API decides what is listed; joining happens in Telegram.
import { act, render, screen, within } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { TelegramGroup } from "@/lib/me";
import en from "../../messages/en.json";

const ask = vi.fn();
vi.mock("@/lib/me", () => ({ telegramGroups: () => ask() }));

const { TelegramGroups } = await import("@/components/account/TelegramGroups");
const t = en.me.telegram.groups;

const group = (over: Partial<TelegramGroup>): TelegramGroup => ({
  title: "Class 9",
  kind: "group",
  joining: "approval",
  state: "none",
  url: "https://t.me/+class9",
  ...over,
});

async function open() {
  const view = render(
    <NextIntlClientProvider locale="en" messages={en}>
      <TelegramGroups />
    </NextIntlClientProvider>,
  );
  await act(async () => {});
  return view;
}

beforeEach(() => ask.mockReset());

describe("TelegramGroups", () => {
  it("says for each group whether I can join, wait or am in", async () => {
    ask.mockResolvedValue([
      group({}),
      group({ title: "Class 10", state: "waiting", url: "https://t.me/+class10" }),
      group({ title: "News", kind: "channel", state: "in", url: "https://t.me/+news" }),
    ]);
    await open();
    const [first, second, third] = screen.getAllByRole("listitem");
    expect(within(first!).getByRole("link", { name: `${t.join}: Class 9` })).toHaveAttribute(
      "href",
      "https://t.me/+class9",
    );
    expect(within(second!).getByText(t.waiting)).toBeInTheDocument();
    expect(within(second!).queryByRole("link")).toBeNull();
    expect(within(third!).getByText(t.in)).toBeInTheDocument();
    expect(within(third!).getByText(t.channel)).toBeInTheDocument();
    expect(within(third!).getByRole("link", { name: `${t.open}: News` })).toBeInTheDocument();
  });

  it("shows nothing when there is no group or the call failed", async () => {
    ask.mockResolvedValue([]);
    expect((await open()).container).toBeEmptyDOMElement();
    ask.mockResolvedValue(null);
    expect((await open()).container).toBeEmptyDOMElement();
  });

  it("asks again on coming back from Telegram, and keeps the list when that fails", async () => {
    ask.mockResolvedValue([group({})]);
    await open();
    ask.mockResolvedValue([group({ state: "in" })]);
    await act(async () => void document.dispatchEvent(new Event("visibilitychange")));
    expect(screen.getByText(t.in)).toBeInTheDocument();
    ask.mockResolvedValue(null);
    await act(async () => void document.dispatchEvent(new Event("visibilitychange")));
    expect(screen.getByText(t.in)).toBeInTheDocument();
  });
});
