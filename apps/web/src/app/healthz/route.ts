// Container healthcheck target (compose dev/CI): answers without rendering a page, so probes cost
// nothing and never warm or cache page renders. Not routed by the proxy (see proxy.ts matcher).
export const dynamic = "force-dynamic";

export function GET() {
  return new Response("ok", { headers: { "Cache-Control": "no-store", "Content-Type": "text/plain" } });
}
