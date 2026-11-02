// Sections linked from the shell that are not built yet. They render the "coming soon" page.
// Remove an entry when its slice ships (contracts/web-routes.md).
export const UPCOMING_ROUTES = [
  { path: "/courses", label: { namespace: "nav", key: "courses" } },
  { path: "/answers", label: { namespace: "nav", key: "answers" } },
  { path: "/institute", label: { namespace: "nav", key: "institute" } },
  { path: "/donate", label: { namespace: "nav", key: "donate" } },
  { path: "/me/learning", label: { namespace: "nav", key: "myLearning" } },
  { path: "/auth/login", label: { namespace: "common", key: "signIn" } },
] as const;

export type UpcomingRoute = (typeof UPCOMING_ROUTES)[number];

export function findUpcomingRoute(path: string): UpcomingRoute | undefined {
  return UPCOMING_ROUTES.find((route) => route.path === path);
}
