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
    // Personal features stay out of the home bundle (005 research R1): the shell and CMS blocks
    // use the shell script instead of route-local progress components.
    files: ["src/blocks/**/*.{ts,tsx}", "src/components/shell/**/*.{ts,tsx}"],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          paths: [{ name: "katex", message: "Use renderMath / renderInlineMath from @/lib/math (server-only)." }],
          patterns: [
            {
              group: [
                "@/components/progress/*",
                "@/lib/progress/*",
                "@/components/engagement/*",
                "@/lib/engagement/*",
                "@/components/qa/client/*",
                "@/lib/qa/*",
                "@/components/sharing/*",
                "@/lib/sharing/*",
                "@/components/donations/client/*",
                "@/lib/donations",
                "@/components/setu/*",
                "@/lib/setu",
                "@/components/search/client/*",
                "@/lib/search/*",
              ],
              message: "Route-local only: a client component here lands in the home bundle (005 research R1).",
            },
            {
              group: ["@/components/blog/*", "!@/components/blog/ArticleCard", "!@/components/blog/ArticleList"],
              message: "Blog pages are route-local; blocks may use only ArticleCard / ArticleList (018).",
            },
            {
              group: ["@/components/ui/client/*", "**/ui/client/*"],
              message: "ADR-0015: interactive kit pieces are route-local, never in blocks or the shell.",
            },
          ],
        },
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
