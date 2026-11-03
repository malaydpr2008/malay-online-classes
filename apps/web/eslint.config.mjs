import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";
import jsxA11y from "eslint-plugin-jsx-a11y";

// eslint-config-next already registers the jsx-a11y plugin; add its full recommended rule set
// (Next enables only a few) without registering the plugin twice.
const a11yRecommended = { rules: jsxA11y.flatConfigs.recommended.rules };

const config = [
  ...nextVitals,
  ...nextTs,
  a11yRecommended,
  {
    rules: {
      "@typescript-eslint/no-unused-vars": ["error", { argsIgnorePattern: "^_", varsIgnorePattern: "^_" }],
    },
  },
  {
    // KaTeX renders on the server only (slice 003 research R12): keep it out of every browser bundle
    files: ["src/**/*.{ts,tsx}"],
    ignores: ["src/lib/math.ts"],
    rules: {
      "no-restricted-imports": [
        "error",
        { paths: [{ name: "katex", message: "Use renderMath / renderInlineMath from @/lib/math (server-only)." }] },
      ],
    },
  },
  {
    ignores: [
      ".next/**",
      "node_modules/**",
      "playwright-report/**",
      "test-results/**",
      ".lighthouseci*/**",
      "next-env.d.ts",
    ],
  },
];

export default config;
