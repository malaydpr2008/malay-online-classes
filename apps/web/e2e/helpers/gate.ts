// The server's deploy gate (home-cloud R17) runs E2E in a deliberately slow VM (`CI_GATE=1`, set by
// scripts/gate/gate.sh). There the suite proves behaviour, not speed: waits are longer and wall-clock
// budgets are reported instead of asserted (the Contract already treats Lighthouse this way). The GitHub
// workflow and local runs keep every budget as a hard assertion.
import { expect, test } from "@playwright/test";

export const GATE = process.env.CI_GATE === "1";

/** A wait that is three times as long in the deploy gate. */
export const slow = (ms: number): number => (GATE ? ms * 3 : ms);

/** Asserts a wall-clock budget; in the deploy gate it is recorded on the test instead. */
export function budget(label: string, measuredMs: number, limitMs: number): void {
  test.info().annotations.push({ type: `${label}-ms`, description: `${measuredMs} (budget ${limitMs})` });
  if (GATE) {
    if (measuredMs >= limitMs) console.log(`[gate] advisory: ${label} took ${measuredMs} ms (budget ${limitMs} ms)`);
    return;
  }
  expect(measuredMs, `${label} within ${limitMs} ms`).toBeLessThan(limitMs);
}
