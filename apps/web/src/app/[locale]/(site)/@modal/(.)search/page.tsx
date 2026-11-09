import { setRequestLocale } from "next-intl/server";
import { SearchDialog } from "@/components/search/client/SearchDialog";
import { SearchMessages } from "@/components/search/SearchMessages";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale }> };

/** `/search` reached by client navigation: the dialog over the current page (slice 010, research R1). */
export default async function SearchDialogRoute({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  return (
    <SearchMessages>
      <SearchDialog locale={locale} />
    </SearchMessages>
  );
}
