"use client";

import { useTranslations } from "next-intl";
import { type FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { ErrorSummary, Notice, TextField } from "@/components/auth/fields";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { useRouter } from "@/i18n/navigation";
import {
  changeRoles,
  getInvites,
  getPeople,
  type Invite,
  makeInvite,
  type NewInvite,
  type Person,
  removePerson,
  type Result,
  type Role,
  withdrawInvite,
} from "@/lib/setu";
import { useInstitute } from "./InstituteShell";
import { Loading, Part, RoleBoxes, useDay, useProblem, useRoleNames } from "./parts";

/** `/setu/{slug}/people` (024 US2): who works here; the head invites, changes roles and removes. */
export function People() {
  const t = useTranslations("setu");
  const problem = useProblem();
  const router = useRouter();
  const { institute, reload, isHead, mayChange } = useInstitute();
  const [people, setPeople] = useState<Person[] | "failed" | null>(null);
  const [invites, setInvites] = useState<Invite[]>([]);
  const [notice, setNotice] = useState<string>();
  const [error, setError] = useState<string>();
  const { slug } = institute;

  const load = useCallback(
    () =>
      Promise.all([getPeople(slug), isHead ? getInvites(slug) : undefined]).then(([found, open]) => {
        setPeople(found.data ?? "failed");
        setInvites(open?.data ?? []);
      }),
    [slug, isHead],
  );

  useEffect(() => {
    void load();
  }, [load]);

  /** Runs a change and shows what came of it; true when it worked. */
  async function run(change: () => Promise<Result<unknown>>, done: string): Promise<boolean> {
    setError(undefined);
    setNotice(undefined);
    const answer = await change();
    if (answer.status < 200 || answer.status > 299) {
      setError(problem(answer));
      // a code that ran out, a role taken away, a pause: the frame shows how things are now
      if (answer.status === 403 || answer.code === "paused") void reload();
      return false;
    }
    setNotice(done);
    await load();
    return true;
  }

  async function leave(person: Person) {
    const answer = await removePerson(slug, person.id);
    if (answer.status === 204) router.push("/setu");
    else setError(problem(answer));
  }

  return (
    <Part title={t("people.title")}>
      {notice ? <Notice>{notice}</Notice> : null}
      <ErrorSummary errors={error ? [error] : []} />
      {people === null ? (
        <Loading />
      ) : people === "failed" ? (
        <Alert variant="warning">{t("loadFailed")}</Alert>
      ) : (
        <ul className="space-y-3" data-testid="setu-people">
          {people.map((person) => (
            <PersonRow
              key={person.id}
              person={person}
              mayChange={mayChange}
              onRoles={async (roles) => {
                const worked = await run(() => changeRoles(slug, person.id, roles), t("saved"));
                if (worked && person.me) await reload(); // one's own menu and buttons follow
                return worked;
              }}
              onRemove={() =>
                person.me
                  ? leave(person)
                  : run(() => removePerson(slug, person.id), t("people.removed", { name: person.name }))
              }
            />
          ))}
        </ul>
      )}
      {mayChange ? <InviteForm slug={slug} name={institute.name} onMade={load} /> : null}
      {isHead && invites.length ? (
        <section aria-labelledby="open-invites" className="space-y-3">
          <h3 id="open-invites" className="text-lg font-semibold text-text">
            {t("people.openInvites")}
          </h3>
          <ul className="space-y-3" data-testid="setu-invites">
            {invites.map((invite) => (
              <InviteRow
                key={invite.id}
                invite={invite}
                onWithdraw={mayChange ? () => run(() => withdrawInvite(slug, invite.id), t("saved")) : undefined}
              />
            ))}
          </ul>
        </section>
      ) : null}
    </Part>
  );
}

function PersonRow({
  person,
  mayChange,
  onRoles,
  onRemove,
}: {
  person: Person;
  mayChange: boolean;
  onRoles: (roles: Role[]) => Promise<boolean>;
  onRemove: () => Promise<unknown>;
}) {
  const t = useTranslations("setu.people");
  const common = useTranslations("setu");
  const roleNames = useRoleNames();
  const day = useDay();
  const [open, setOpen] = useState<"roles" | "remove" | null>(null);
  const [chosen, setChosen] = useState<Role[]>(person.roles);
  const [pending, setPending] = useState(false);
  const { me, name } = person;

  async function act(action: () => Promise<unknown>) {
    setPending(true);
    await action();
    setPending(false);
  }

  return (
    <li className={cardClasses({ className: "space-y-4 p-5" })}>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 space-y-1">
          <p className="font-semibold break-words text-text">
            {name} {me ? <Badge>{t("you")}</Badge> : null}
          </p>
          {person.email ? <p className="text-sm break-all text-muted">{person.email}</p> : null}
          <p className="text-sm text-text">{roleNames(person.roles)}</p>
          <p className="text-sm text-muted">{t("since", { date: day(person.since) })}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {mayChange ? (
            <Button
              variant="outline"
              aria-expanded={open === "roles"}
              aria-label={t("changeNamed", { name })}
              onClick={() => {
                setChosen(person.roles);
                setOpen(open === "roles" ? null : "roles");
              }}
            >
              {t("change")}
            </Button>
          ) : null}
          {me || mayChange ? (
            <Button
              variant="ghost"
              aria-expanded={open === "remove"}
              aria-label={me ? undefined : t("removeNamed", { name })}
              onClick={() => setOpen(open === "remove" ? null : "remove")}
            >
              {t(me ? "leave" : "remove")}
            </Button>
          ) : null}
        </div>
      </div>
      {open === "roles" ? (
        <div className="space-y-3 border-t border-border pt-4">
          <RoleBoxes
            legend={t("rolesOf")}
            chosen={chosen}
            onChange={setChosen}
            error={chosen.length ? undefined : common("errors.role_missing")}
          />
          <div className="flex flex-wrap gap-3">
            <Button
              loading={pending}
              disabled={!chosen.length}
              onClick={() => void act(async () => (await onRoles(chosen)) && setOpen(null))}
            >
              {t("save")}
            </Button>
            <Button variant="outline" disabled={pending} onClick={() => setOpen(null)}>
              {common("cancel")}
            </Button>
          </div>
        </div>
      ) : null}
      {open === "remove" ? (
        <div className="space-y-3 border-t border-border pt-4">
          <p className="text-text">{me ? t("leaveSure") : t("removeSure", { name })}</p>
          <div className="flex flex-wrap gap-3">
            <Button variant="danger" loading={pending} onClick={() => void act(onRemove)}>
              {t(me ? "leaveYes" : "removeYes")}
            </Button>
            <Button variant="outline" disabled={pending} onClick={() => setOpen(null)}>
              {common("cancel")}
            </Button>
          </div>
        </div>
      ) : null}
    </li>
  );
}

function InviteRow({ invite, onWithdraw }: { invite: Invite; onWithdraw?: () => Promise<unknown> }) {
  const t = useTranslations("setu.people");
  const roleNames = useRoleNames();
  const day = useDay();
  return (
    <li className={cardClasses({ className: "flex flex-wrap items-center justify-between gap-4 p-5" })}>
      <div className="min-w-0">
        <p className="font-semibold break-words text-text">{invite.name}</p>
        <p className="text-sm text-muted">
          {roleNames(invite.roles)} · {t("until", { date: day(invite.expires_at, true) })}
        </p>
      </div>
      {onWithdraw ? (
        <Button
          variant="outline"
          aria-label={t("withdrawNamed", { name: invite.name })}
          onClick={() => void onWithdraw()}
        >
          {t("withdraw")}
        </Button>
      ) : null}
    </li>
  );
}

function InviteForm({ slug, name, onMade }: { slug: string; name: string; onMade: () => Promise<void> }) {
  const t = useTranslations("setu.people");
  const common = useTranslations("setu");
  const problem = useProblem();
  const [roles, setRoles] = useState<Role[]>([]);
  const [made, setMade] = useState<NewInvite>();
  const [errors, setErrors] = useState<{ name?: string; roles?: string; form?: string }>({});
  const [pending, setPending] = useState(false);
  const form = useRef<HTMLFormElement>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const who = String(new FormData(event.currentTarget).get("person") ?? "").trim();
    const found = {
      ...(who ? {} : { name: common("errors.required") }),
      ...(roles.length ? {} : { roles: common("errors.role_missing") }),
    };
    setErrors(found);
    setMade(undefined);
    if (Object.keys(found).length) return;
    setPending(true);
    const answer = await makeInvite(slug, who, roles);
    setPending(false);
    if (!answer.data) return setErrors({ form: problem(answer) });
    setMade(answer.data);
    setRoles([]);
    form.current?.reset();
    await onMade();
  }

  return (
    <section
      aria-labelledby="invite-title"
      className={cardClasses({ variant: "outlined", className: "space-y-5 p-5 sm:p-6" })}
    >
      <div className="space-y-2">
        <h3 id="invite-title" className="text-lg font-semibold text-text">
          {t("inviteTitle")}
        </h3>
        <p className="max-w-prose text-muted">{t("inviteBody")}</p>
      </div>
      {made ? <NewLink invite={made} institute={name} /> : null}
      <form ref={form} onSubmit={onSubmit} noValidate className="max-w-xl space-y-4">
        <ErrorSummary errors={errors.form ? [errors.form] : []} />
        <TextField label={t("inviteName")} name="person" maxLength={80} autoComplete="off" error={errors.name} />
        <RoleBoxes legend={t("rolesOf")} chosen={roles} onChange={setRoles} error={errors.roles} />
        <Button type="submit" size="lg" loading={pending}>
          {t("inviteMake")}
        </Button>
      </form>
    </section>
  );
}

/** The link, this one time, with the two ways people here send it. */
function NewLink({ invite, institute }: { invite: NewInvite; institute: string }) {
  const t = useTranslations("setu.people");
  const [copied, setCopied] = useState(false);
  const field = useRef<HTMLInputElement>(null);
  const text = t("whatsappText", { institute, url: invite.url });

  async function copy() {
    try {
      await navigator.clipboard.writeText(invite.url);
      setCopied(true);
    } catch {
      field.current?.select(); // the browser refused: marked, ready to copy by hand
    }
  }

  return (
    <div className="max-w-xl space-y-4 rounded-lg bg-surface-2 p-5" data-testid="setu-new-link">
      <div role="status">
        <p className="font-semibold text-text">{t("linkTitle", { name: invite.name })}</p>
        <p className="text-sm text-text">{t("linkBody")}</p>
      </div>
      <TextField ref={field} label={t("link")} value={invite.url} readOnly />
      <div className="flex flex-wrap gap-3">
        <a
          href={`https://wa.me/?text=${encodeURIComponent(text)}`}
          target="_blank"
          rel="noopener noreferrer"
          className={buttonClasses({ variant: "primary" })}
        >
          {t("whatsapp")}
        </a>
        <Button variant="outline" onClick={() => void copy()}>
          {t("copy")}
        </Button>
        <span role="status" className="self-center text-sm text-text">
          {copied ? t("copied") : null}
        </span>
      </div>
    </div>
  );
}
