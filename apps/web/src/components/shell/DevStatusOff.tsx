// Stand-in for DevStatus when NEXT_PUBLIC_SHOW_DEV_STATUS is not "true" (see next.config.ts):
// production bundles never contain the badge or the API client it uses.
export function DevStatus(_props: { intervalMs?: number }) {
  return null;
}
