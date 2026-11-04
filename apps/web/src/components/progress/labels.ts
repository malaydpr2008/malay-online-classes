/** Strings for the route-local progress components, passed as props (CLAUDE.md: labels as props). */
export type ProgressLabels = {
  resumingFrom: string;
  startOver: string;
  continueReading: string;
  markComplete: string;
  completedUndo: string;
  nextIn: string;
  cancelNext: string;
  progress: string;
  resumeLesson: string;
  save: string;
  saved: string;
  saveFailed: string;
  signInNote: string;
  signIn: string;
  dismiss: string;
};

export function fill(template: string, values: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (match, name: string) => String(values[name] ?? match));
}
