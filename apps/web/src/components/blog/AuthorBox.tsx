import { useTranslations } from "next-intl";
import { Picture } from "@/components/cms/Picture";
import { cardClasses } from "@/components/ui/card";
import { Link } from "@/i18n/navigation";
import type { ArticleDetail } from "@/lib/blog";

type Author = ArticleDetail["authors"][number];

/** "About the author" after an article: photo, name (links to the author's list) and short bio. */
export function AuthorBox({ author }: { author: Author }) {
  const t = useTranslations("blog");
  return (
    <section
      aria-label={t("aboutAuthor")}
      className={cardClasses({ variant: "muted", className: "flex items-start gap-4 p-5" })}
    >
      {author.photo && (
        <Picture
          image={{ ...author.photo, alt: "" }}
          sizes="4rem"
          className="size-16 shrink-0 rounded-full object-cover"
        />
      )}
      <div>
        <p className="text-xs font-semibold tracking-wide text-muted uppercase">{t("aboutAuthor")}</p>
        <p className="mt-1 text-lg font-semibold text-text">
          <Link href={`/blog/author/${author.slug}`} prefetch={false} className="underline-offset-4 hover:underline">
            {author.name}
          </Link>
        </p>
        {author.bio && <p className="mt-1 text-muted">{author.bio}</p>}
      </div>
    </section>
  );
}
