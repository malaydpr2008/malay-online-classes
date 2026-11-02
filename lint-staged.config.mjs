// Run by the pre-commit hook on staged files only. ESLint runs inside apps/web so its flat config applies.
import path from "node:path";

const webRelative = (files) => files.map((f) => path.relative("apps/web", f)).join(" ");

export default {
  "apps/web/**/*.{ts,tsx,mjs}": (files) => [
    `pnpm --filter web exec eslint --fix --max-warnings=0 ${webRelative(files)}`,
    `prettier --write ${files.join(" ")}`,
  ],
  "{apps/web,packages,scripts}/**/*.{json,css,mjs}": (files) =>
    files.length ? [`prettier --write --ignore-unknown ${files.join(" ")}`] : [],
  "packages/**/*.ts": (files) => [`prettier --write ${files.join(" ")}`],
};
