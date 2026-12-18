import { describe, expect, it } from "vitest";
import { errorKey, isRateLimited, safeNext } from "@/lib/auth";

describe("safeNext (no open redirects)", () => {
  it.each([
    ["/me", "/me"],
    ["/hi/courses?x=1#top", "/hi/courses?x=1#top"],
    ["/admin/", "/admin/"],
    // 026g: the shared sign-in returns to the provider's authorize address with its whole query.
    [
      "/identity/o/authorize?client_id=community&redirect_uri=https%3A%2F%2Fc.example%2Fcb&response_type=code&scope=openid+email&state=s1&nonce=n1",
      "/identity/o/authorize?client_id=community&redirect_uri=https%3A%2F%2Fc.example%2Fcb&response_type=code&scope=openid+email&state=s1&nonce=n1",
    ],
  ])("allows same-origin path %s", (input, expected) => {
    expect(safeNext(input)).toBe(expected);
  });

  it.each([
    "https://evil.example/",
    "//evil.example/path",
    "/\\evil.example",
    "javascript:alert(1)",
    "evil",
    "",
    null,
    undefined,
  ])("rejects %s", (input) => {
    expect(safeNext(input as string | null, "/fallback")).toBe("/fallback");
  });
});

describe("error mapping", () => {
  it("maps known allauth codes and falls back to generic", () => {
    expect(errorKey({ code: "invalid_code", message: "" })).toBe("errors.invalid_code");
    expect(errorKey({ code: "something_new", message: "" })).toBe("errors.generic");
  });

  it("treats 429 and the login lockout code as rate limited", () => {
    const base = { user: null, pendingFlow: null, errors: [] };
    expect(isRateLimited({ ...base, status: 429 })).toBe(true);
    expect(isRateLimited({ ...base, status: 400, errors: [{ code: "too_many_login_attempts", message: "" }] })).toBe(
      true,
    );
    expect(isRateLimited({ ...base, status: 400 })).toBe(false);
  });
});
