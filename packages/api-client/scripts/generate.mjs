#!/usr/bin/env node
// schema.yml (from `manage.py spectacular`) -> src/schema.d.ts. Run via `just gen-client`.
// Output is deterministic (LF line endings, no timestamps) so CI can fail on any drift.
import { readFileSync, writeFileSync } from "node:fs";
import openapiTS, { astToString } from "openapi-typescript";

const schemaUrl = new URL("../schema.yml", import.meta.url);
const outFile = new URL("../src/schema.d.ts", import.meta.url);

// Normalise the schema file too (spectacular writes CRLF on Windows).
const raw = readFileSync(schemaUrl, "utf8");
const normalised = raw.replace(/\r\n/g, "\n");
if (normalised !== raw) writeFileSync(schemaUrl, normalised);

const ast = await openapiTS(schemaUrl, { alphabetize: true });
const header = [
  "/**",
  " * GENERATED from packages/api-client/schema.yml by scripts/generate.mjs — do not edit.",
  " * Regenerate with `just gen-client`.",
  " */",
  "",
].join("\n");
writeFileSync(outFile, `${header}\n${astToString(ast)}`.replace(/\r\n/g, "\n"));
console.log("api-client: wrote src/schema.d.ts");
