import { Copy } from "lucide-react";
import { useTranslations } from "next-intl";
import { domId } from "./tabs-script";
import type { BlockProps } from "./types";

const LANGUAGE_LABEL: Record<string, string> = {
  text: "Text",
  python: "Python",
  javascript: "JavaScript",
  typescript: "TypeScript",
  html: "HTML",
  css: "CSS",
  java: "Java",
  c: "C",
  cpp: "C++",
  csharp: "C#",
  php: "PHP",
  sql: "SQL",
  bash: "Shell",
  json: "JSON",
  yaml: "YAML",
  go: "Go",
  kotlin: "Kotlin",
  swift: "Swift",
  ruby: "Ruby",
  rust: "Rust",
};

/**
 * Wires the copy button: reveals it (it stays hidden without JS), copies the code's text and announces
 * "Copied" through the live region. An inline script, not a client component (002 research R16).
 */
function copyScript(elementId: string, copied: string): string {
  const id = JSON.stringify(elementId);
  const done = JSON.stringify(copied);
  return `(function(){var e=document.getElementById(${id});if(!e||!navigator.clipboard)return;var b=e.querySelector("[data-copy]"),c=e.querySelector("code"),s=e.querySelector("[data-status]");if(!b||!c)return;b.hidden=false;b.addEventListener("click",function(){navigator.clipboard.writeText(c.textContent||"").then(function(){if(s){s.textContent=${done};setTimeout(function(){s.textContent=""},2000)}})})})()`;
}

/** #17 Code — highlighted on the server (Pygments tokens from the API, research R9). */
export function Code({ value, id }: BlockProps<"code">) {
  const t = useTranslations("blocks.code");
  const elementId = `code-${domId(id)}`;
  const language = LANGUAGE_LABEL[value.language] ?? value.language;
  const label = value.filename || language;
  const highlighted = new Set(value.highlight);
  return (
    <figure id={elementId} className="code-block overflow-hidden rounded-lg border border-border">
      <figcaption className="flex min-h-11 items-center justify-between gap-3 border-b border-border bg-surface-2 px-4 text-sm">
        <span className="font-mono text-text">{label}</span>
        <span className="flex items-center gap-3">
          {value.filename && <span className="text-muted">{language}</span>}
          <span data-status="" aria-live="polite" className="text-success" />
          <button
            type="button"
            data-copy=""
            hidden
            suppressHydrationWarning
            className="inline-flex min-h-9 items-center gap-1.5 rounded-md px-2 font-medium text-text hover:bg-surface"
          >
            <Copy aria-hidden="true" className="size-4" />
            {t("copy")}
          </button>
        </span>
      </figcaption>
      {/* eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex -- scrollable: keyboard users must reach it */}
      <pre tabIndex={0} aria-label={t("codeLabel", { name: label })} className="overflow-x-auto py-3 text-sm leading-6">
        <code className="block min-w-max font-mono">
          {value.lines.map((line, index) => (
            <span
              key={index}
              data-highlight={highlighted.has(index + 1) ? "" : undefined}
              className="code-line block px-4"
            >
              {line.map((token, i) =>
                token.c ? (
                  <span key={i} className={`tok-${token.c}`}>
                    {token.t}
                  </span>
                ) : (
                  token.t
                ),
              )}
              {"\n"}
            </span>
          ))}
        </code>
      </pre>
      <script dangerouslySetInnerHTML={{ __html: copyScript(elementId, t("copied")) }} />
    </figure>
  );
}
