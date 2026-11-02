#!/usr/bin/env node
// Fails (exit 1) when the en/hi message files do not have identical key sets.
// Usage: node scripts/check-i18n.mjs [messagesDir]   (default: apps/web/messages)
import { readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

export const LOCALES = ["en", "hi"];

/** Flatten nested message objects into dotted keys: {a: {b: "x"}} -> ["a.b"]. */
export function flattenKeys(obj, prefix = "") {
  return Object.entries(obj).flatMap(([key, value]) => {
    const path = prefix ? `${prefix}.${key}` : key;
    return value !== null && typeof value === "object" ? flattenKeys(value, path) : [path];
  });
}

/** Keys present in `base` but missing from `other`, and vice versa. */
export function diffKeys(base, other) {
  const a = new Set(flattenKeys(base));
  const b = new Set(flattenKeys(other));
  return {
    missing: [...a].filter((k) => !b.has(k)).sort(),
    extra: [...b].filter((k) => !a.has(k)).sort(),
  };
}

export function checkDir(dir) {
  const load = (locale) => JSON.parse(readFileSync(join(dir, `${locale}.json`), "utf8"));
  const [base, ...rest] = LOCALES;
  const reference = load(base);
  const problems = [];
  for (const locale of rest) {
    const { missing, extra } = diffKeys(reference, load(locale));
    missing.forEach((k) => problems.push(`${locale}.json is missing "${k}"`));
    extra.forEach((k) => problems.push(`${locale}.json has extra key "${k}" (not in ${base}.json)`));
  }
  return problems;
}

const isMain = process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href;
if (isMain) {
  const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
  const dir = resolve(process.argv[2] ?? join(root, "apps/web/messages"));
  const problems = checkDir(dir);
  if (problems.length) {
    console.error(`i18n check failed (${problems.length}):\n  - ${problems.join("\n  - ")}`);
    process.exit(1);
  }
  console.log(`i18n check passed: ${LOCALES.join(", ")} have identical keys`);
}
