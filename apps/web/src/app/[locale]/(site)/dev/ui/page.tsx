import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import type { ReactNode } from "react";
import { Alert } from "@/components/ui/alert";
import { Avatar } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses, Spinner } from "@/components/ui/button";
import { Card, CardBody, CardFooter, CardHeader, CardMedia, type CardVariant } from "@/components/ui/card";
import { CtaButton } from "@/components/cms/CmsLink";
import { BUTTON_ICONS } from "@/blocks/icons";
import { Checkbox, Radio, Switch } from "@/components/ui/choice";
import { Dialog, DialogBody, DialogFooter, DialogHeader } from "@/components/ui/dialog";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorText, Field, Help, Label } from "@/components/ui/field";
import {
  BookmarksArt,
  DiscussionArt,
  ErrorArt,
  LearningArt,
  NotFoundArt,
  QuestionsArt,
  SearchArt,
} from "@/components/ui/illustrations";
import { Input, Select, Textarea } from "@/components/ui/input";
import { menuItemClasses, Popover } from "@/components/ui/popover";
import { Progress, ProgressRing } from "@/components/ui/progress";
import { SectionHeading } from "@/components/ui/section-heading";
import { Separator } from "@/components/ui/separator";
import { Skeleton, SkeletonCard } from "@/components/ui/skeleton";
import { Table, TableCell, TableHead, TableHeaderCell, TableRow } from "@/components/ui/table";
import { Tabs } from "@/components/ui/tabs";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale }> };

export const metadata: Metadata = { robots: { index: false, follow: false } };

// Full class strings so Tailwind generates them (no string building).
const SWATCHES: [string, string][] = [
  ["bg", "bg-bg"],
  ["surface", "bg-surface"],
  ["surface-2", "bg-surface-2"],
  ["border", "bg-border"],
  ["border-strong", "bg-border-strong"],
  ["text", "bg-text"],
  ["muted", "bg-muted"],
  ["primary", "bg-primary"],
  ["accent", "bg-accent"],
  ["accent-soft", "bg-accent-soft"],
  ["success", "bg-success"],
  ["success-soft", "bg-success-soft"],
  ["warning", "bg-warning"],
  ["warning-soft", "bg-warning-soft"],
  ["danger", "bg-danger"],
  ["danger-soft", "bg-danger-soft"],
  ["info", "bg-info"],
  ["info-soft", "bg-info-soft"],
  ["ring", "bg-ring"],
  ["skeleton", "bg-skeleton"],
];

const TYPE: [string, string][] = [
  ["5xl", "text-5xl font-heading tracking-heading"],
  ["4xl", "text-4xl font-heading tracking-heading"],
  ["3xl", "text-3xl font-heading tracking-heading"],
  ["2xl", "text-2xl font-semibold"],
  ["xl", "text-xl font-semibold"],
  ["lg", "text-lg"],
  ["base", "text-base"],
  ["sm", "text-sm"],
  ["xs", "text-xs"],
];

const SPACING: [string, string][] = [
  ["8 px", "w-2"],
  ["16 px", "w-4"],
  ["24 px", "w-6"],
  ["32 px", "w-8"],
  ["48 px", "w-12"],
  ["64 px", "w-16"],
  ["96 px", "w-24"],
];

const RADII: [string, string][] = [
  ["sm 8", "rounded-sm"],
  ["md 12", "rounded-md"],
  ["lg 16", "rounded-lg"],
  ["xl 24", "rounded-xl"],
  ["full", "rounded-full"],
];

const SHADOWS: [string, string][] = [
  ["xs", "shadow-xs"],
  ["sm", "shadow-sm"],
  ["md", "shadow-md"],
  ["lg", "shadow-lg"],
  ["card-hover", "shadow-card-hover"],
];

const SECTIONS = [
  "colours",
  "type",
  "spacing",
  "radius",
  "shadows",
  "buttons",
  "badges",
  "cards",
  "headings",
  "alerts",
  "forms",
  "choices",
  "tabs",
  "table",
  "progress",
  "skeletons",
  "empty",
  "illustrations",
  "dialogs",
  "avatars",
  "blockThemes",
] as const;

function Section({ id, title, children }: { id: string; title: string; children: ReactNode }) {
  return (
    <section
      id={`ui-${id}`}
      aria-labelledby={`ui-${id}-title`}
      className="scroll-mt-24 space-y-6 border-t border-border pt-10"
    >
      <SectionHeading id={`ui-${id}-title`} title={title} level={2} />
      {children}
    </section>
  );
}

/**
 * Design system preview (slice 016a US1, FR-009): the foundation and every kit component in every variant and state,
 * in the current language and theme. Only in builds with NEXT_PUBLIC_DEV_ROUTES=true (dev and the CI stack).
 */
export default async function DesignSystemPage({ params }: Props) {
  if (process.env.NEXT_PUBLIC_DEV_ROUTES !== "true") notFound();
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("devUi");
  const s = (key: string) => t(`sample.${key}`);
  const ui = await getTranslations("ui");
  const empty = await getTranslations("empty");

  const sampleCard = (variant: CardVariant) => (
    <Card variant={variant} as="article">
      <CardMedia>
        <div className="block-gradient grid size-full place-items-center text-2xl font-bold text-text">
          {s("cardTitle")}
        </div>
      </CardMedia>
      <CardHeader>
        <div className="flex flex-wrap gap-2">
          <Badge variant="accent">{s("badgeFree")}</Badge>
          <Badge variant="info">{s("badgeHindi")}</Badge>
        </div>
        <h3 className="text-lg font-semibold">{s("cardTitle")}</h3>
      </CardHeader>
      <CardBody>
        <p className="text-sm text-muted">{s("cardMeta")}</p>
        <Progress value={40} label={s("progressLabel")} />
      </CardBody>
      <CardFooter>
        <Button size="sm" variant="outline">
          {s("more")}
        </Button>
      </CardFooter>
    </Card>
  );

  return (
    <div className="mx-auto max-w-6xl space-y-10 px-4 pt-12 pb-24 sm:px-6">
      <header className="space-y-4">
        <SectionHeading title={t("title")} description={t("intro")} level={1} />
        <nav aria-label={t("index")}>
          <ul className="flex flex-wrap gap-2 text-sm">
            {SECTIONS.map((id) => (
              <li key={id}>
                <a href={`#ui-${id}`} className={buttonClasses({ variant: "outline", size: "sm" })}>
                  {t(id)}
                </a>
              </li>
            ))}
          </ul>
        </nav>
      </header>

      <Section id="colours" title={t("colours")}>
        <ul className="grid grid-cols-2 gap-4 sm:grid-cols-4 lg:grid-cols-5">
          {SWATCHES.map(([name, cls]) => (
            <li key={name} className="space-y-2">
              <div className={`h-16 rounded-md border border-border ${cls}`} />
              <p className="font-mono text-sm text-text">{name}</p>
            </li>
          ))}
        </ul>
      </Section>

      <Section id="type" title={t("type")}>
        <div className="space-y-4">
          {TYPE.map(([name, cls]) => (
            <div key={name} className="flex flex-col gap-1 sm:flex-row sm:items-baseline sm:gap-6">
              <span className="w-16 shrink-0 font-mono text-xs text-muted">{name}</span>
              <p className={`${cls} text-text`}>{s("heading")}</p>
            </div>
          ))}
          <p className="max-w-prose text-muted">{s("paragraph")}</p>
        </div>
      </Section>

      <Section id="spacing" title={t("spacing")}>
        <ul className="space-y-2">
          {SPACING.map(([name, cls]) => (
            <li key={name} className="flex items-center gap-4">
              <span className="w-16 font-mono text-xs text-muted">{name}</span>
              <span className={`h-4 rounded-sm bg-accent ${cls}`} />
            </li>
          ))}
        </ul>
      </Section>

      <Section id="radius" title={t("radius")}>
        <ul className="flex flex-wrap gap-6">
          {RADII.map(([name, cls]) => (
            <li key={name} className="space-y-2 text-center">
              <div className={`size-20 border-2 border-primary bg-surface-2 ${cls}`} />
              <p className="font-mono text-xs text-muted">{name}</p>
            </li>
          ))}
        </ul>
      </Section>

      <Section id="shadows" title={t("shadows")}>
        <ul className="flex flex-wrap gap-6">
          {SHADOWS.map(([name, cls]) => (
            <li key={name} className="space-y-2 text-center">
              <div className={`size-24 rounded-lg bg-surface ${cls}`} />
              <p className="font-mono text-xs text-muted">{name}</p>
            </li>
          ))}
        </ul>
      </Section>

      <Section id="buttons" title={t("buttons")}>
        <div className="space-y-6">
          {(["accent", "primary", "outline", "ghost", "link", "danger"] as const).map((variant) => (
            <div key={variant} className="flex flex-wrap items-center gap-3">
              <span className="w-20 font-mono text-xs text-muted">{variant}</span>
              <Button variant={variant} size="lg">
                {s("start")}
              </Button>
              <Button variant={variant}>{variant === "danger" ? s("delete") : s("save")}</Button>
              <Button variant={variant} size="sm">
                {s("more")}
              </Button>
              <Button variant={variant} disabled>
                {s("save")}
              </Button>
              <Button variant={variant} loading>
                {s("loading")}
              </Button>
            </div>
          ))}
          <div className="flex flex-wrap items-center gap-3">
            <span className="w-20 font-mono text-xs text-muted">icon</span>
            <Button variant="outline" size="icon" label={s("icon")}>
              <svg
                aria-hidden="true"
                viewBox="0 0 16 16"
                className="size-4"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.75"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M11 3.5 6 8l5 4.5" />
              </svg>
            </Button>
            <Button variant="ghost" size="icon" label={s("icon")}>
              <Spinner />
            </Button>
          </div>
          {/* slice 018a: the CMS buttons editors place, every style × size with and without an icon */}
          {(["solid", "outline", "ghost", "link"] as const).map((style) => (
            <div key={style} className="flex flex-wrap items-center gap-3" data-ui="cms-buttons">
              <span className="w-20 font-mono text-xs text-muted">cms {style}</span>
              {(["lg", "md", "sm"] as const).flatMap((size) => [
                <CtaButton key={`${size}-plain`} cta={{ link: cmsLink(s("more")), style, size, icon: null }} />,
                <CtaButton
                  key={`${size}-icon`}
                  cta={{ link: cmsLink(s("start")), style, size, icon: "arrow-right" }}
                />,
              ])}
            </div>
          ))}
          <div className="flex flex-wrap items-center gap-3">
            <span className="w-20 font-mono text-xs text-muted">cms icons</span>
            {(Object.keys(BUTTON_ICONS) as (keyof typeof BUTTON_ICONS)[]).map((icon) => (
              <CtaButton key={icon} cta={{ link: cmsLink(icon), style: "outline", size: "md", icon }} />
            ))}
          </div>
        </div>
      </Section>

      <Section id="badges" title={t("badges")}>
        <div className="flex flex-wrap gap-2">
          <Badge>{s("badgeDraft")}</Badge>
          <Badge variant="accent">{s("badgeFree")}</Badge>
          <Badge variant="success">{s("badgeDone")}</Badge>
          <Badge variant="warning">{s("badgeNew")}</Badge>
          <Badge variant="danger">{s("badgeLive")}</Badge>
          <Badge variant="info">{s("badgeHindi")}</Badge>
          <Badge variant="outline">{s("cardMeta")}</Badge>
        </div>
      </Section>

      <Section id="cards" title={t("cards")}>
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {sampleCard("default")}
          {sampleCard("interactive")}
          {sampleCard("muted")}
          {/* slice 018a: the editor's card styles (elevated = default) */}
          {sampleCard("outlined")}
          {sampleCard("plain")}
        </div>
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          <SkeletonCard />
          <Card>
            <CardBody>
              <div className="relative h-12">
                <ProgressRing value={65} label={s("progressLabel")} className="start-0 end-auto top-0" />
              </div>
              <p className="text-sm text-muted">{s("progressLabel")}</p>
            </CardBody>
          </Card>
        </div>
      </Section>

      <Section id="headings" title={t("headings")}>
        <SectionHeading
          eyebrow={s("eyebrow")}
          title={s("sectionTitle")}
          description={s("sectionBody")}
          action={
            <a href="#ui-headings" className={buttonClasses({ variant: "link" })}>
              {s("more")}
            </a>
          }
        />
        <SectionHeading align="center" level={3} title={s("sectionTitle")} description={s("sectionBody")} />
      </Section>

      <Section id="alerts" title={t("alerts")}>
        <div className="grid gap-4 md:grid-cols-2">
          <Alert variant="info" title={s("alertTitle")}>
            {s("alertInfo")}
          </Alert>
          <Alert variant="success">{s("alertSuccess")}</Alert>
          <Alert
            variant="warning"
            action={
              <Button size="sm" variant="outline">
                {s("save")}
              </Button>
            }
          >
            {s("alertWarning")}
          </Alert>
          <Alert variant="danger" title={s("alertTitle")}>
            {s("alertDanger")}
          </Alert>
        </div>
      </Section>

      <Section id="forms" title={t("forms")}>
        <div className="grid max-w-3xl gap-6 md:grid-cols-2">
          <Field id="ui-name" label={s("name")} help={s("nameHelp")} required marker={ui("required")}>
            {(control) => <Input {...control} autoComplete="name" defaultValue={s("person")} />}
          </Field>
          <Field id="ui-email" label={s("email")} error={s("emailError")} marker={ui("optional")}>
            {(control) => <Input {...control} type="email" defaultValue="asha@" />}
          </Field>
          <Field id="ui-subject" label={s("subject")}>
            {(control) => (
              <Select {...control} defaultValue="maths">
                <option value="maths">{s("subjectMaths")}</option>
                <option value="science">{s("subjectScience")}</option>
              </Select>
            )}
          </Field>
          <Field id="ui-disabled" label={s("subject")}>
            {(control) => <Input {...control} disabled defaultValue={s("subjectScience")} controlSize="lg" />}
          </Field>
          <Field id="ui-message" label={s("message")} className="md:col-span-2">
            {(control) => <Textarea {...control} rows={4} />}
          </Field>
          <div className="space-y-1.5 md:col-span-2">
            <Label htmlFor="ui-bare">{s("name")}</Label>
            <Input id="ui-bare" aria-describedby="ui-bare-help ui-bare-error" aria-invalid />
            <ErrorText id="ui-bare-error">{s("emailError")}</ErrorText>
            <Help id="ui-bare-help">{s("nameHelp")}</Help>
          </div>
        </div>
      </Section>

      <Section id="choices" title={t("choices")}>
        <div className="grid max-w-3xl gap-8 md:grid-cols-3">
          <div>
            <Checkbox name="agree" label={s("agree")} hint={s("agreeHint")} defaultChecked />
            <Checkbox name="agree2" label={s("agree")} disabled />
          </div>
          <fieldset>
            <legend className="text-sm font-semibold text-text">{s("level")}</legend>
            <Radio name="level" value="b" label={s("beginner")} defaultChecked />
            <Radio name="level" value="a" label={s("advanced")} />
          </fieldset>
          <div>
            <Switch name="notify" label={s("notify")} defaultChecked />
            <Switch name="notify2" label={s("notify")} />
          </div>
        </div>
      </Section>

      <Section id="tabs" title={t("tabs")}>
        <Tabs
          id="ui-tabs-underline"
          label={s("tabsLabel")}
          items={[s("tab1"), s("tab2"), s("tab3")].map((title) => ({
            title,
            content: <p className="text-muted">{s("tabBody")}</p>,
          }))}
        />
        <Tabs
          id="ui-tabs-pill"
          variant="pill"
          label={s("tabsLabel")}
          items={[s("tab1"), s("tab2")].map((title) => ({
            title,
            content: <p className="text-muted">{s("tabBody")}</p>,
          }))}
        />
      </Section>

      <Section id="table" title={t("table")}>
        {(["default", "compact"] as const).map((variant) => (
          <Table key={variant} caption={s("tableCaption")} variant={variant}>
            <TableHead>
              <TableRow>
                <TableHeaderCell>{s("colDay")}</TableHeaderCell>
                <TableHeaderCell>{s("colTopic")}</TableHeaderCell>
                <TableHeaderCell>{s("colTime")}</TableHeaderCell>
              </TableRow>
            </TableHead>
            <tbody>
              <TableRow>
                <TableCell>{s("monday")}</TableCell>
                <TableCell>{s("topic1")}</TableCell>
                <TableCell>17:00</TableCell>
              </TableRow>
              <TableRow>
                <TableCell>{s("tuesday")}</TableCell>
                <TableCell>{s("topic2")}</TableCell>
                <TableCell>17:00</TableCell>
              </TableRow>
            </tbody>
          </Table>
        ))}
      </Section>

      <Section id="progress" title={t("progress")}>
        <div className="max-w-md space-y-4">
          <Progress value={0} label={s("progressLabel")} />
          <Progress value={45} label={s("progressLabel")} />
          <Progress value={100} label={s("progressLabel")} />
          <Progress value={70} label={s("progressLabel")} tone="accent" />
          <div className="relative h-12">
            <ProgressRing value={30} label={s("progressLabel")} className="start-0 end-auto top-0" />
          </div>
        </div>
      </Section>

      <Section id="skeletons" title={t("skeletons")}>
        <div aria-busy="true" className="grid max-w-3xl gap-6 md:grid-cols-2">
          <div className="space-y-3">
            <Skeleton shape="circle" />
            <Skeleton />
            <Skeleton className="w-3/4" />
            <Skeleton shape="block" />
          </div>
          <SkeletonCard />
        </div>
      </Section>

      <Section id="empty" title={t("empty")}>
        <div className="grid gap-6 md:grid-cols-2">
          <EmptyState
            art={<LearningArt />}
            title={empty("learning.title")}
            body={empty("learning.body")}
            action={
              <a href="#ui-empty" className={buttonClasses({ variant: "accent" })}>
                {empty("learning.action")}
              </a>
            }
          />
          <EmptyState art={<SearchArt />} title={empty("search.title")} body={empty("search.body")} level={3} />
        </div>
      </Section>

      <Section id="illustrations" title={t("illustrations")}>
        <ul className="grid grid-cols-2 gap-6 sm:grid-cols-4">
          {[
            ["Learning", <LearningArt key="l" />],
            ["Search", <SearchArt key="s" />],
            ["Questions", <QuestionsArt key="q" />],
            ["Discussion", <DiscussionArt key="d" />],
            ["Bookmarks", <BookmarksArt key="b" />],
            ["NotFound", <NotFoundArt key="n" />],
            ["Error", <ErrorArt key="e" />],
          ].map(([name, art]) => (
            <li
              key={name as string}
              className="grid place-items-center gap-2 rounded-lg border border-border bg-surface p-4"
            >
              {art}
              <span className="font-mono text-xs text-muted">{name}</span>
            </li>
          ))}
        </ul>
      </Section>

      <Section id="dialogs" title={t("dialogs")}>
        <div className="flex flex-wrap gap-3">
          {/* invoker commands open the modal copy without script where supported */}
          <button
            type="button"
            {...{ commandfor: "ui-dialog-modal", command: "show-modal" }}
            className={buttonClasses({ variant: "outline" })}
          >
            {s("dialogTitle")}
          </button>
          <button type="button" popoverTarget="ui-popover" className={buttonClasses({ variant: "outline" })}>
            {s("openMenu")}
          </button>
        </div>
        <Popover id="ui-popover" className="fixed inset-auto top-1/3 left-1/2 -translate-x-1/2">
          <ul>
            {[s("menuItem1"), s("menuItem2"), s("menuItem3")].map((item) => (
              <li key={item}>
                <a href="#ui-dialogs" className={menuItemClasses()}>
                  {item}
                </a>
              </li>
            ))}
          </ul>
        </Popover>
        <Dialog id="ui-dialog-modal" aria-labelledby="ui-dialog-modal-title">
          <DialogHeader title={s("dialogTitle")} titleId="ui-dialog-modal-title" closeLabel={ui("close")} />
          <DialogBody>
            <p className="text-muted">{s("dialogBody")}</p>
          </DialogBody>
        </Dialog>
        {/* a static copy, so screenshots show the dialog without opening it */}
        <div className="grid gap-6 lg:grid-cols-2">
          <Dialog open aria-labelledby="ui-dialog-static-title" className="static max-h-none w-full">
            <DialogHeader
              title={s("dialogTitle")}
              titleId="ui-dialog-static-title"
              closeLabel={ui("close")}
              description={s("dialogBody")}
            />
            <DialogBody>
              <Field id="ui-dialog-message" label={s("message")}>
                {(control) => <Textarea {...control} rows={3} />}
              </Field>
            </DialogBody>
            <DialogFooter>
              <Button variant="ghost">{s("cancel")}</Button>
              <Button variant="primary">{s("save")}</Button>
            </DialogFooter>
          </Dialog>
          <div className="min-w-56 self-start rounded-lg border border-border bg-surface p-2 text-text shadow-lg">
            {[s("menuItem1"), s("menuItem2")].map((item) => (
              <a key={item} href="#ui-dialogs" className={menuItemClasses()}>
                {item}
              </a>
            ))}
            <Separator className="my-1" />
            <a href="#ui-dialogs" className={menuItemClasses("text-danger")}>
              {s("menuItem3")}
            </a>
          </div>
        </div>
      </Section>

      <Section id="avatars" title={t("avatars")}>
        <div className="flex items-center gap-4">
          <Avatar name={s("person")} size="sm" />
          <Avatar name={s("person")} />
          <Avatar name={s("person")} size="lg" />
          <Separator orientation="vertical" decorative={false} />
          <span className="text-text">{s("person")}</span>
        </div>
      </Section>

      <Section id="blockThemes" title={t("blockThemes")}>
        <div className="grid gap-6 md:grid-cols-2">
          {(["block-brand", "block-dark"] as const).map((theme) => (
            <div key={theme} className={`${theme} space-y-4 rounded-xl bg-bg p-6 text-text`}>
              <SectionHeading
                eyebrow={s("eyebrow")}
                title={s("sectionTitle")}
                description={s("sectionBody")}
                level={3}
              />
              <div className="flex flex-wrap gap-3">
                <Button variant="accent">{s("start")}</Button>
                <Button variant="outline">{s("more")}</Button>
              </div>
              <div className="flex flex-wrap gap-2">
                <Badge variant="accent">{s("badgeFree")}</Badge>
                <Badge variant="success">{s("badgeDone")}</Badge>
              </div>
              <Alert variant="info">{s("alertInfo")}</Alert>
            </div>
          ))}
        </div>
      </Section>
    </div>
  );
}

/** A link for the CMS button samples (to this page, so axe and keyboard checks stay on it). */
function cmsLink(label: string) {
  return { label, href: "/dev/ui#ui-buttons", external: false };
}
