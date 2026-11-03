/** Player keyboard map (004 contracts/web-routes.md, US2-7). Pure, so it is unit-tested. */

export type KeyAction =
  | { type: "toggle" }
  | { type: "skip"; seconds: number }
  | { type: "volume"; delta: number }
  | { type: "mute" }
  | { type: "captions" }
  | { type: "fullscreen" }
  | { type: "speed"; step: number }
  | { type: "jump"; fraction: number }
  | { type: "shortcuts" }
  | { type: "escape" };

export const SPEEDS = [0.5, 0.75, 1, 1.25, 1.5, 1.75, 2] as const;

export function keyAction(key: string): KeyAction | null {
  switch (key) {
    case " ":
    case "k":
    case "K":
      return { type: "toggle" };
    case "j":
    case "J":
      return { type: "skip", seconds: -10 };
    case "l":
    case "L":
      return { type: "skip", seconds: 10 };
    case "ArrowLeft":
      return { type: "skip", seconds: -5 };
    case "ArrowRight":
      return { type: "skip", seconds: 5 };
    case "ArrowUp":
      return { type: "volume", delta: 0.1 };
    case "ArrowDown":
      return { type: "volume", delta: -0.1 };
    case "m":
    case "M":
      return { type: "mute" };
    case "c":
    case "C":
      return { type: "captions" };
    case "f":
    case "F":
      return { type: "fullscreen" };
    case "<":
    case ",":
      return { type: "speed", step: -1 };
    case ">":
    case ".":
      return { type: "speed", step: 1 };
    case "?":
      return { type: "shortcuts" };
    case "Escape":
      return { type: "escape" };
    default:
      return /^[0-9]$/.test(key) ? { type: "jump", fraction: Number(key) / 10 } : null;
  }
}

/** Keys inside these elements belong to the element (typing, sliders, menus), not the player. */
export function ownsKeys(target: EventTarget | null, key: string): boolean {
  if (!(target instanceof HTMLElement)) return false;
  if (target.isContentEditable || ["TEXTAREA", "SELECT"].includes(target.tagName)) return true;
  if (target instanceof HTMLInputElement) {
    if (target.type === "range") return key.startsWith("Arrow") || key === "Home" || key === "End";
    return true;
  }
  if (target.closest('[role="menu"]')) return true;
  return (key === " " || key === "Enter") && target.tagName === "BUTTON";
}

export function nextSpeed(current: number, step: number): number {
  const index = SPEEDS.findIndex((speed) => speed >= current);
  const at = index === -1 ? SPEEDS.length - 1 : index;
  return SPEEDS[Math.min(SPEEDS.length - 1, Math.max(0, at + step))] ?? 1;
}
