#!/usr/bin/env node
// Gate/CI parity (slice 014, FR-004, research R2): every check the GitHub workflow runs (jobs api, web,
// contract, e2e; Lighthouse is CI-only) must also be in the deploy gate (scripts/gate/*.sh), or the server's
// gate would pass commits the dev CI fails. Setup lines (installs, caches, versions, logs) are ignored.
//   node scripts/check-gate-parity.mjs [--workflow file] [--steps file ...]
import { readFileSync } from "node:fs";

const args = process.argv.slice(2);
const option = (name) => {
  const values = [];
  args.forEach((arg, i) => arg === name && args[i + 1] && values.push(args[i + 1]));
  return values;
};
const workflow = option("--workflow")[0] ?? ".github/workflows/ci.yml";
const stepFiles = option("--steps");
const gateFiles = stepFiles.length ? stepFiles : ["scripts/gate/steps.sh", "scripts/gate/gate.sh"];

const CHECKED_JOBS = new Set(["api", "web", "contract", "e2e"]);
// Not checks: environment setup, diagnostics and shell control lines.
const IGNORE = [
  /\binstall\b/,
  /apt-get/,
  /\buv sync\b/,
  /fetch_model\.sh/,
  /playwright --version/,
  /\blogs --tail\b/,
  /^echo\b/,
  /^exit\b/,
  /^(done|fi|then|else)$/,
  /^for \w+ in\b/,
];

/** The commands of each `run:` step in the checked jobs (block scalars give one command per line). */
export function workflowCommands(text) {
  const lines = text.split(/\r?\n/);
  const commands = [];
  let inJobs = false;
  let job = null;
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (/^jobs:\s*$/.test(line)) {
      inJobs = true;
      continue;
    }
    if (inJobs && /^\S/.test(line)) inJobs = false;
    const jobMatch = inJobs && line.match(/^ {2}([\w-]+):\s*$/);
    if (jobMatch) {
      job = jobMatch[1];
      continue;
    }
    if (!job || !CHECKED_JOBS.has(job)) continue;
    const run = line.match(/^(\s*)(?:- )?run:\s*(.*)$/);
    if (!run) continue;
    const indent = run[1].length;
    if (run[2] === "|" || run[2] === ">-" || run[2] === "|-") {
      for (let j = i + 1; j < lines.length; j++) {
        const body = lines[j];
        if (body.trim() && body.search(/\S/) <= indent) break;
        if (body.trim()) commands.push({ job, command: body.trim() });
        i = j;
      }
    } else {
      commands.push({ job, command: run[2].trim() });
    }
  }
  return commands;
}

/** Spelling differences that don't change what is checked. */
export function normalize(command) {
  return command
    .replace(/^if !\s*/, "")
    .replace(/;\s*then$/, "")
    .replace(/^(\w+=("[^"]*"|'[^']*'|\S+)\s+)+/, "") // leading VAR=value assignments
    .replace(/\s-p\s+[\w-]+/g, "") // compose project names differ per runner
    .replace(/\s--shard=(\$\{\{[^}]*\}\}\S*|\S+)/g, "") // CI splits E2E across two jobs
    .replace(/\\(["$])/g, "$1") // shell escapes in the gate's quoted step strings
    .replace(/\s+/g, " ")
    .trim();
}

export function missingFromGate(workflowText, gateText) {
  const gate = normalize(gateText.replace(/\n/g, " "));
  return workflowCommands(workflowText)
    .map(({ job, command }) => ({ job, command, normalized: normalize(command) }))
    .filter(({ normalized }) => normalized && !IGNORE.some((re) => re.test(normalized)))
    .filter(({ normalized }) => !gate.includes(normalized));
}

const isMain = import.meta.url === `file://${process.argv[1]}` || process.argv[1]?.endsWith("check-gate-parity.mjs");
if (isMain) {
  const missing = missingFromGate(
    readFileSync(workflow, "utf8"),
    gateFiles.map((f) => readFileSync(f, "utf8")).join("\n"),
  );
  if (missing.length) {
    console.error("gate parity: CI checks missing from the deploy gate (scripts/gate/steps.sh):");
    for (const m of missing) console.error(`  [${m.job}] ${m.command}`);
    process.exit(1);
  }
  console.log("gate parity: every CI check is in the deploy gate");
}
