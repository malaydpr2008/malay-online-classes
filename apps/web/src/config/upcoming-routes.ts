// Sections linked from the shell that are not built yet. They render the "coming soon" page.
// Remove an entry when its slice ships (contracts/web-routes.md). `/institute` left in slice 016: it is a CMS
// page that is a 404 until an Editor publishes it, and every link to it hides itself until then.
export type UpcomingRoute = { path: string; label: { namespace: "nav"; key: string } };

export const UPCOMING_ROUTES: readonly UpcomingRoute[] = [];

export function findUpcomingRoute(path: string): UpcomingRoute | undefined {
  return UPCOMING_ROUTES.find((route) => route.path === path);
}
