/**
 * A Visitor's progress, on their device only (FR-015, research R6). A display-only mirror of the rules
 * (constitution I, exception b): thresholds come from the API, and the server re-decides everything at
 * the merge. The shell script reads the same key to merge it after sign-in.
 */
const KEY = "moc-progress";
export const LOCAL_LIMIT = 500;

export type LocalEntry = {
  course: string;
  position: number;
  percent: number;
  completed_at: string | null;
  touched_at: string;
};

type Stored = { v: 1; lessons: Record<string, LocalEntry> };

function read(): Stored {
  try {
    const parsed = JSON.parse(localStorage.getItem(KEY) ?? "null");
    if (parsed?.v === 1 && parsed.lessons && typeof parsed.lessons === "object") return parsed as Stored;
  } catch {
    // unavailable or corrupt: treated as empty
  }
  return { v: 1, lessons: {} };
}

function write(stored: Stored): void {
  const entries = Object.entries(stored.lessons);
  if (entries.length > LOCAL_LIMIT) {
    entries.sort(([, a], [, b]) => b.touched_at.localeCompare(a.touched_at));
    stored.lessons = Object.fromEntries(entries.slice(0, LOCAL_LIMIT));
  }
  try {
    localStorage.setItem(KEY, JSON.stringify(stored));
  } catch {
    // private mode or full: the player and reader carry on, progress just isn't remembered
  }
}

function changed(lesson: string, course: string, update: (entry: LocalEntry) => void): LocalEntry {
  const stored = read();
  const now = new Date().toISOString();
  const entry = stored.lessons[lesson] ?? { course, position: 0, percent: 0, completed_at: null, touched_at: now };
  update(entry);
  entry.touched_at = now;
  stored.lessons[lesson] = entry;
  write(stored);
  return entry;
}

export function localReport(
  lesson: string,
  course: string,
  position: number,
  percent: number,
  autoCompleteAt: number | null,
): LocalEntry {
  return changed(lesson, course, (entry) => {
    entry.position = position;
    entry.percent = Math.max(entry.percent, percent);
    if (!entry.completed_at && autoCompleteAt !== null && percent >= autoCompleteAt) {
      entry.completed_at = new Date().toISOString();
    }
  });
}

export function localSetComplete(lesson: string, course: string, complete: boolean): LocalEntry {
  return changed(lesson, course, (entry) => {
    if (complete) {
      entry.completed_at ??= new Date().toISOString();
    } else {
      entry.completed_at = null;
      entry.percent = 0;
    }
  });
}

export function localCourse(course: string): Record<string, LocalEntry> {
  return Object.fromEntries(Object.entries(read().lessons).filter(([, entry]) => entry.course === course));
}

/** The server's resume rule (FR-012), for display on the device. `order` is the course's reading order. */
export function localResume(order: string[], entries: Record<string, LocalEntry>): string | null {
  const touched = order.filter((key) => entries[key]);
  if (touched.length === 0) return null;
  const last = touched.reduce((a, b) => ((entries[a]?.touched_at ?? "") >= (entries[b]?.touched_at ?? "") ? a : b));
  if (!entries[last]?.completed_at) return last;
  const after = order.slice(order.indexOf(last) + 1).find((key) => !entries[key]?.completed_at);
  return after ?? order[0] ?? null;
}
