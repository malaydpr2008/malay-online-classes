import { timingSafeEqual } from "node:crypto";
import { revalidatePath, revalidateTag } from "next/cache";
import { CMS_TAG } from "@/lib/cms";

/**
 * Internal CMS → web update signal (specs/002-cms-core-home/contracts/revalidation.md).
 * Called by the API's Celery task on publish; the router answers 404 for this path publicly (FR-018).
 */
function authorised(request: Request): boolean {
  const expected = process.env.CMS_REVALIDATE_SECRET ?? "";
  const given = request.headers.get("x-revalidate-secret") ?? "";
  if (!expected) return false;
  // compare byte lengths: a non-ASCII header of the right string length would make timingSafeEqual throw (a 500)
  const a = Buffer.from(given);
  const b = Buffer.from(expected);
  return a.length === b.length && timingSafeEqual(a, b);
}

export async function POST(request: Request) {
  if (!authorised(request)) {
    return Response.json({ revalidated: false }, { status: 401 });
  }
  // expire: 0 → the next request re-fetches (no stale content), so changes show within seconds (SC-001).
  revalidateTag(CMS_TAG, { expire: 0 });
  // pages rendered while the API was unreachable (e.g. at build time) carry no CMS fetch: refresh them too
  revalidatePath("/", "layout");
  return Response.json({ revalidated: true, tags: [CMS_TAG], now: Date.now() });
}
