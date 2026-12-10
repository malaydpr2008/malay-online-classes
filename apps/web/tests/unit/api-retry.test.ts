// A read whose reused connection was just closed by the API is asked once more; nothing else is.
import { describe, expect, it, vi } from "vitest";
import { retryClosed } from "@/lib/api";

const closed = (code: string) => Object.assign(new TypeError("fetch failed"), { cause: { code } });
const get = () => new Request("http://api:8000/api/v1/cms/site/");

describe("retryClosed", () => {
  it.each(["ECONNRESET", "UND_ERR_SOCKET"])("asks again after %s", async (code) => {
    const ask = vi.fn().mockRejectedValueOnce(closed(code)).mockResolvedValue(new Response("ok"));
    expect(await (await retryClosed(ask)(get())).text()).toBe("ok");
    expect(ask).toHaveBeenCalledTimes(2);
  });

  it("gives up after the second time", async () => {
    const ask = vi.fn().mockRejectedValue(closed("ECONNRESET"));
    await expect(retryClosed(ask)(get())).rejects.toThrow("fetch failed");
    expect(ask).toHaveBeenCalledTimes(2);
  });

  it("leaves other failures, and everything that writes, alone", async () => {
    const down = vi.fn().mockRejectedValue(closed("ECONNREFUSED"));
    await expect(retryClosed(down)(get())).rejects.toThrow();
    expect(down).toHaveBeenCalledTimes(1);
    const write = vi.fn().mockRejectedValue(closed("ECONNRESET"));
    await expect(retryClosed(write)(new Request("http://api:8000/", { method: "POST" }))).rejects.toThrow();
    expect(write).toHaveBeenCalledTimes(1);
  });
});
