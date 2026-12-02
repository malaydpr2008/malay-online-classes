// Slice 016a US1 (contracts/ui-kit.md): the kit renders on the server, maps variants to token classes and carries
// its accessibility wiring.
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { Alert } from "@/components/ui/alert";
import { Avatar, initials } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { Card, CardMedia } from "@/components/ui/card";
import { Checkbox, Switch } from "@/components/ui/choice";
import { DialogHeader } from "@/components/ui/dialog";
import { EmptyState } from "@/components/ui/empty-state";
import { Field } from "@/components/ui/field";
import * as art from "@/components/ui/illustrations";
import { Input, Select } from "@/components/ui/input";
import { Progress, ProgressRing } from "@/components/ui/progress";
import { Skeleton, SkeletonCard } from "@/components/ui/skeleton";
import { Table } from "@/components/ui/table";
import { Tabs } from "@/components/ui/tabs";

const html = (node: React.ReactElement) => renderToStaticMarkup(node);
const doc = (node: React.ReactElement) => {
  const host = document.createElement("div");
  host.innerHTML = html(node);
  return host;
};

describe("Button", () => {
  it("keeps today's API and default (accent, md)", () => {
    expect(buttonClasses()).toContain("bg-accent");
    expect(buttonClasses()).toContain("min-h-11");
    expect(buttonClasses({ variant: "primary", size: "lg" })).toContain("bg-primary");
  });

  it("is type=button by default and names icon-only buttons", () => {
    const button = doc(
      <Button size="icon" label="Share">
        <svg />
      </Button>,
    ).querySelector("button")!;
    expect(button.getAttribute("type")).toBe("button");
    expect(button.getAttribute("aria-label")).toBe("Share");
  });

  it("loading disables and announces busy", () => {
    const button = doc(<Button loading>Save</Button>).querySelector("button")!;
    expect(button.hasAttribute("disabled")).toBe(true);
    expect(button.getAttribute("aria-busy")).toBe("true");
  });

  it("link variant drops side padding", () => {
    expect(buttonClasses({ variant: "link" })).not.toMatch(/\bpx-/);
  });
});

describe("Field and controls", () => {
  it("wires id, help, error and invalid state into the control", () => {
    const host = doc(
      <Field id="email" label="Email" help="We never share it." error="Enter a valid email address.">
        {(control) => <Input {...control} type="email" />}
      </Field>,
    );
    const input = host.querySelector("input")!;
    expect(host.querySelector("label")!.getAttribute("for")).toBe("email");
    expect(input.id).toBe("email");
    expect(input.getAttribute("aria-invalid")).toBe("true");
    expect(input.getAttribute("aria-describedby")).toBe("email-error email-help");
    expect(host.querySelector("#email-error")!.textContent).toContain("Enter a valid");
  });

  it("text controls are at least 44 px tall and use the 3:1 border token", () => {
    const input = doc(<Input aria-label="x" />).querySelector("input")!;
    expect(input.className).toContain("min-h-11");
    expect(input.className).toContain("border-border-strong");
    expect(doc(<Select aria-label="x" />).querySelector("select")!.className).toContain("appearance-none");
  });

  it("switch is a checkbox with role=switch inside its label", () => {
    const host = doc(<Switch label="Email me" />);
    const input = host.querySelector("input")!;
    expect(input.getAttribute("role")).toBe("switch");
    expect(input.closest("label")!.textContent).toContain("Email me");
    expect(doc(<Checkbox label="Agree" />).querySelector("label")!.className).toContain("min-h-11");
  });
});

describe("display components", () => {
  it("badges and cards use tokens", () => {
    expect(html(<Badge variant="success">Done</Badge>)).toContain("bg-success-soft text-success");
    expect(html(<Card>x</Card>)).toContain("rounded-lg");
    expect(html(<CardMedia>x</CardMedia>)).toContain("aspect-video");
  });

  it("danger alerts interrupt, others are polite", () => {
    expect(doc(<Alert variant="danger">x</Alert>).firstElementChild!.getAttribute("role")).toBe("alert");
    expect(doc(<Alert>x</Alert>).firstElementChild!.getAttribute("role")).toBe("status");
  });

  it("progress exposes its value", () => {
    const bar = doc(<Progress value={42.4} label="Course progress" />).firstElementChild!;
    expect(bar.getAttribute("role")).toBe("progressbar");
    expect(bar.getAttribute("aria-valuenow")).toBe("42");
    expect(bar.getAttribute("aria-label")).toBe("Course progress");
    const ring = doc(<ProgressRing value={150} label="Done" />).firstElementChild as HTMLElement;
    expect(ring.getAttribute("role")).toBe("img");
    expect(ring.style.getPropertyValue("--progress")).toBe("100%");
  });

  it("skeletons are hidden from screen readers", () => {
    expect(doc(<Skeleton />).firstElementChild!.getAttribute("aria-hidden")).toBe("true");
    expect(doc(<SkeletonCard />).firstElementChild!.getAttribute("aria-hidden")).toBe("true");
  });

  it("tabs render every panel with a heading for no-JS readers", () => {
    const host = doc(
      <Tabs
        id="t"
        label="Sections"
        items={[
          { title: "One", content: "1" },
          { title: "Two", content: "2" },
        ]}
      />,
    );
    expect(host.querySelector('[data-enhance="tabs"]')).not.toBeNull();
    expect(host.querySelectorAll("[data-tab-panel]")).toHaveLength(2);
    expect(host.querySelector("[data-tablist]")!.getAttribute("aria-label")).toBe("Sections");
  });

  it("tables have a caption and a keyboard-scrollable wrapper", () => {
    const host = doc(
      <Table caption="Plan">
        <tbody />
      </Table>,
    );
    expect(host.querySelector("caption")!.textContent).toBe("Plan");
    expect(host.firstElementChild!.getAttribute("tabindex")).toBe("0");
  });

  it("dialog close button works without script and has a name", () => {
    const host = doc(<DialogHeader title="Report" titleId="r" closeLabel="Close" />);
    expect(host.querySelector('form[method="dialog"] button')!.getAttribute("aria-label")).toBe("Close");
  });

  it("avatars show initials, never more than two letters", () => {
    expect(initials("asha  verma kumari")).toBe("AV");
    expect(doc(<Avatar name="Asha Verma" />).textContent).toBe("AV");
  });

  it("empty state renders a heading at the requested level", () => {
    const host = doc(<EmptyState art={<art.SearchArt />} title="No results" level={3} />);
    expect(host.querySelector("h3")!.textContent).toBe("No results");
  });
});

describe("illustrations", () => {
  it.each(Object.entries(art))("%s is decorative and under 2 KB", (_name, Component) => {
    const markup = html(<Component />);
    expect(markup).toContain('aria-hidden="true"');
    expect(markup.length).toBeLessThan(2048);
  });
});

describe("no component suppresses the global focus outline", () => {
  const dir = join(__dirname, "../../src/components/ui");
  it.each(readdirSync(dir).filter((name) => name.endsWith(".tsx")))("%s", (name) => {
    expect(readFileSync(join(dir, name), "utf8")).not.toMatch(/\boutline-none\b|focus:outline-none/);
  });
});
