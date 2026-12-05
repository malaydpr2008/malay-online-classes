import { UserRound } from "lucide-react";
import type { Schemas } from "@moc/api-client";
import { Picture } from "@/components/cms/Picture";
import type { BlockProps } from "./types";
import { SectionHeading } from "@/components/ui/section-heading";
import { cardClasses } from "@/components/ui/card";
import { CARD_VARIANT } from "./card-style";

type Person = BlockProps<"instructor_spotlight">["value"]["instructors"][number];

function Photo({ photo, large }: { photo: Schemas["Image"] | null; large: boolean }) {
  const size = large ? "size-40 md:size-48" : "size-20";
  if (!photo) {
    return (
      <div className={`flex shrink-0 items-center justify-center rounded-full bg-surface-2 ${size}`}>
        <UserRound aria-hidden="true" className={`text-muted ${large ? "size-16" : "size-9"}`} />
      </div>
    );
  }
  return (
    <div className={`shrink-0 overflow-hidden rounded-full ${size}`}>
      <Picture image={{ ...photo, alt: "" }} sizes={large ? "192px" : "80px"} className="size-full object-cover" />
    </div>
  );
}

/**
 * #9 Instructor spotlight (slice 009, research R12): one teacher large, or a grid. People come from the
 * API in the page's language. Photos are decorative (the name is right next to them). In the grid, two people
 * fill the row on desktop instead of leaving a third column empty (slice 016 UI review).
 */
export function InstructorSpotlight({ value }: BlockProps<"instructor_spotlight">) {
  if (!value.instructors.length) return null;
  const single = value.variant === "single";
  return (
    <div>
      {value.heading && <SectionHeading title={value.heading} className="mb-8" />}
      {single ? (
        <Single person={value.instructors[0]!} />
      ) : (
        <ul className={`grid gap-5 sm:grid-cols-2 ${value.instructors.length >= 3 ? "lg:grid-cols-3" : ""}`.trim()}>
          {value.instructors.map((person, i) => (
            <li
              key={i}
              className={cardClasses({ variant: CARD_VARIANT[value.card_style], className: "flex gap-4 p-5" })}
            >
              <Photo photo={person.photo} large={false} />
              <div>
                <h3 className="text-lg font-semibold text-text">{person.name}</h3>
                {person.title && <p className="text-sm text-muted">{person.title}</p>}
                {person.bio && <p className="mt-2 text-sm text-text">{person.bio}</p>}
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function Single({ person }: { person: Person }) {
  return (
    <div className="flex flex-col items-center gap-6 rounded-xl border border-border bg-surface p-8 text-center text-text shadow-md md:flex-row md:items-start md:text-start">
      <Photo photo={person.photo} large />
      <div>
        <h3 className="text-2xl font-bold text-text">{person.name}</h3>
        {person.title && <p className="mt-1 text-muted">{person.title}</p>}
        {person.bio && <p className="mt-4 text-lg text-text">{person.bio}</p>}
      </div>
    </div>
  );
}
