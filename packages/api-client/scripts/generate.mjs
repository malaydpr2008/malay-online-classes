#!/usr/bin/env node
// OpenAPI documents -> TypeScript types. Run via `just gen-client`.
//   schema.yml (manage.py spectacular)          -> src/schema.d.ts  (our DRF API)
//   auth.json  (manage.py export_auth_schema)   -> src/auth.d.ts    (allauth headless)
// Output is deterministic (LF line endings, no timestamps) so CI can fail on any drift.
import { readFileSync, writeFileSync } from "node:fs";
import openapiTS, { astToString } from "openapi-typescript";

const SPECS = [
  { input: "../schema.yml", output: "../src/schema.d.ts" },
  { input: "../auth.json", output: "../src/auth.d.ts" },
];

for (const { input, output } of SPECS) {
  const schemaUrl = new URL(input, import.meta.url);
  // Normalise line endings of the input too (spectacular writes CRLF on Windows).
  const raw = readFileSync(schemaUrl, "utf8");
  const normalised = raw.replace(/\r\n/g, "\n");
  if (normalised !== raw) writeFileSync(schemaUrl, normalised);

  const ast = await openapiTS(schemaUrl, { alphabetize: true });
  const header = [
    "/**",
    ` * GENERATED from packages/api-client/${input.slice(3)} by scripts/generate.mjs — do not edit.`,
    " * Regenerate with `just gen-client`.",
    " */",
    "",
  ].join("\n");
  writeFileSync(new URL(output, import.meta.url), `${header}\n${astToString(ast)}`.replace(/\r\n/g, "\n"));
  console.log(`api-client: wrote ${output.slice(3)}`);
}
