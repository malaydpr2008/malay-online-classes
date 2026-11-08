/**
 * "About this video" (slice 007a R12): a video lesson's plain-text description, YouTube's for
 * synced lessons. Server component: paragraphs on blank lines, line breaks kept, http(s) links
 * made clickable; everything else stays text (React escapes it), so no markup gets through.
 */
const URL_PATTERN = /(https?:\/\/[^\s<>"]+)/g;
const TRAILING = /[.,;:!?)\]}'"]+$/;

function linkify(line: string, key: string) {
  const parts = line.split(URL_PATTERN);
  return parts.map((part, index) => {
    if (index % 2 === 0) return part;
    const trail = part.match(TRAILING)?.[0] ?? "";
    const href = trail ? part.slice(0, -trail.length) : part;
    return (
      <span key={`${key}-${index}`}>
        <a
          href={href}
          rel="nofollow ugc noopener noreferrer"
          target="_blank"
          className="font-semibold break-words text-text underline decoration-accent decoration-2 underline-offset-4"
        >
          {href}
        </a>
        {trail}
      </span>
    );
  });
}

export function AboutVideo({ text, heading }: { text: string; heading: string }) {
  const paragraphs = text
    .replace(/\r\n?/g, "\n")
    .split(/\n\s*\n/)
    .map((paragraph) => paragraph.trim())
    .filter(Boolean);
  if (!paragraphs.length) return null;
  return (
    <section aria-labelledby="about-video-title" className="mb-8 rounded-lg border border-border bg-surface p-4 sm:p-6">
      <h2 id="about-video-title" className="mb-3 text-lg font-bold text-text">
        {heading}
      </h2>
      <div className="space-y-3 text-text">
        {paragraphs.map((paragraph, p) => (
          <p key={p} className="whitespace-pre-line">
            {linkify(paragraph, String(p))}
          </p>
        ))}
      </div>
    </section>
  );
}
