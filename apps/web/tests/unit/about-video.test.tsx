// Slice 007a: "About this video" renders plain text with safe links (FR-020, FR-021a).
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { AboutVideo } from "@/components/courses/AboutVideo";

describe("AboutVideo", () => {
  it("splits paragraphs and keeps line breaks", () => {
    const { container } = render(<AboutVideo heading="About this video" text={"One\nTwo\n\nThree"} />);
    expect(screen.getByRole("heading", { name: "About this video" })).toBeTruthy();
    const paragraphs = container.querySelectorAll("p");
    expect(paragraphs).toHaveLength(2);
    expect(paragraphs[0]?.textContent).toBe("One\nTwo");
  });

  it("links http(s) URLs safely and leaves trailing punctuation outside", () => {
    render(<AboutVideo heading="About" text="Notes: https://example.com/motion. More soon" />);
    const link = screen.getByRole("link", { name: "https://example.com/motion" });
    expect(link.getAttribute("href")).toBe("https://example.com/motion");
    expect(link.getAttribute("rel")).toBe("nofollow ugc noopener noreferrer");
    expect(link.parentElement?.textContent).toBe("https://example.com/motion.");
  });

  it("shows markup as text", () => {
    const { container } = render(
      <AboutVideo heading="About" text={'<script>alert(1)</script> <a href="javascript:x">x</a>'} />,
    );
    expect(container.querySelector("script")).toBeNull();
    expect(container.querySelectorAll("a")).toHaveLength(0);
    expect(container.textContent).toContain("<script>alert(1)</script>");
  });

  it("does not link other schemes", () => {
    const { container } = render(<AboutVideo heading="About" text="javascript:alert(1) ftp://x.y" />);
    expect(container.querySelectorAll("a")).toHaveLength(0);
  });

  it("renders nothing when empty", () => {
    const { container } = render(<AboutVideo heading="About" text={"  \n\n "} />);
    expect(container.innerHTML).toBe("");
  });
});
