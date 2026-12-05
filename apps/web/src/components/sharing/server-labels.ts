import "server-only";
import { getTranslations } from "next-intl/server";
import type { ShareKind, ShareLabels } from "./labels";

const TEXT_KEY = {
  course: "textCourse",
  lesson: "textLesson",
  path: "textPath",
  question: "textQuestion",
  article: "textArticle",
} as const satisfies Record<ShareKind, string>;

/** Placeholders go back in as `{name}`; `fill()` sets them where the values are known. */
export async function shareLabels(kind: ShareKind): Promise<ShareLabels> {
  const t = await getTranslations("share");
  return {
    share: t("share"),
    sheetTitle: t("sheetTitle"),
    whatsapp: t("whatsapp"),
    facebook: t("facebook"),
    copy: t("copy"),
    copied: t("copied"),
    copyFailed: t("copyFailed"),
    linkLabel: t("linkLabel"),
    startAt: t("startAt", { time: "{time}" }),
    close: t("close"),
    text: t(TEXT_KEY[kind], { title: "{title}", url: "{url}" }),
  };
}
