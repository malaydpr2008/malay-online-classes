// Slice 014 (FR-004, research R1/R2): the deploy gate must run every check the dev CI runs, with the same
// pinned toolbox versions as the repo.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
// @ts-expect-error — plain ESM script without type declarations
import { missingFromGate, normalize, workflowCommands } from "../../../../scripts/check-gate-parity.mjs";

const root = resolve(__dirname, "../../../..");
const read = (path: string) => readFileSync(resolve(root, path), "utf8");

const WORKFLOW = `
name: CI
jobs:
  api:
    steps:
      - run: uv sync --frozen --group dev
      - name: Ruff
        run: uv run ruff check .
      - name: Tests
        run: SEARCH_MODEL_DIR="$HOME/x" uv run pytest
  contract:
    steps:
      - name: Fail if stale
        run: |
          if ! git diff --exit-code -- packages/api-client; then
            echo "stale"
            exit 1
          fi
  lighthouse:
    steps:
      - run: pnpm lighthouse-only-check
`;

describe("gate parity", () => {
  it("reads single-line and block run steps of the checked jobs only", () => {
    const commands = workflowCommands(WORKFLOW).map((c: { command: string }) => c.command);
    expect(commands).toContain("uv run ruff check .");
    expect(commands).toContain("if ! git diff --exit-code -- packages/api-client; then");
    expect(commands).not.toContain("pnpm lighthouse-only-check");
  });

  it("ignores env prefixes, shard and project flags, and shell escapes", () => {
    expect(normalize('SEARCH_MODEL_DIR="$HOME/x" uv run pytest')).toBe("uv run pytest");
    expect(normalize("pnpm --filter web e2e --workers=2 --shard=${{ matrix.shard }}/2")).toBe(
      "pnpm --filter web e2e --workers=2",
    );
    expect(normalize("docker compose -p moc-ci -f f.yml up")).toBe("docker compose -f f.yml up");
    expect(normalize('curl \\"\\$CI_SITE_URL/x\\"')).toBe('curl "$CI_SITE_URL/x"');
  });

  it("passes when the gate has every check, and names a missing one", () => {
    const full = "cd apps/api && uv run ruff check . && uv run pytest\ngit diff --exit-code -- packages/api-client";
    expect(missingFromGate(WORKFLOW, full)).toEqual([]);
    const missing = missingFromGate(
      WORKFLOW,
      "cd apps/api && uv run pytest\ngit diff --exit-code -- packages/api-client",
    );
    expect(missing.map((m: { command: string }) => m.command)).toEqual(["uv run ruff check ."]);
  });

  it("holds for the real workflow and gate steps", () => {
    const gate = read("scripts/gate/steps.sh") + "\n" + read("scripts/gate/gate.sh");
    expect(missingFromGate(read(".github/workflows/ci.yml"), gate)).toEqual([]);
  });

  it("builds the toolbox from the repo's own pinned versions", () => {
    const gate = read("scripts/gate/gate.sh");
    expect(gate).toContain("'@playwright/test':");
    expect(gate).toContain('"packageManager"');
    const dockerfile = read("infra/docker/gate/Dockerfile");
    const apiDockerfile = read("apps/api/Dockerfile");
    const uvPin = apiDockerfile.match(/ghcr\.io\/astral-sh\/uv:[\d.]+/)?.[0];
    expect(uvPin).toBeTruthy();
    expect(dockerfile).toContain(uvPin);
    const ciNode = read(".github/workflows/ci.yml").match(/NODE_VERSION: "(\d+)"/)?.[1];
    expect(dockerfile).toMatch(new RegExp(`ARG NODE_VERSION=${ciNode}\\.\\d+\\.\\d+`));
  });
});
