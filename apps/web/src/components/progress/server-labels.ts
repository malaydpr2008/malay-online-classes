import "server-only";
import { getTranslations } from "next-intl/server";
import type { ProgressLabels } from "./labels";

/** Messages are precompiled, so placeholders go back in as `{name}` and `fill()` sets them at runtime. */
export async function progressLabels(): Promise<ProgressLabels> {
  const lesson = await getTranslations("lesson");
  const course = await getTranslations("course");
  const learning = await getTranslations("learning");
  return {
    resumingFrom: lesson("resumingFrom", { time: "{time}" }),
    startOver: lesson("startOver"),
    continueReading: lesson("continueReading"),
    markComplete: lesson("markComplete"),
    completedUndo: lesson("completedUndo"),
    nextIn: lesson("nextIn", { seconds: "{seconds}" }),
    cancelNext: lesson("cancelNext"),
    progress: course("progress", { completed: "{completed}", total: "{total}" }),
    resumeLesson: course("resumeLesson", { lesson: "{lesson}" }),
    save: course("save"),
    saved: course("saved"),
    saveFailed: course("saveFailed"),
    signInNote: learning("signInNote"),
    signIn: learning("signIn"),
    dismiss: learning("dismiss"),
  };
}
