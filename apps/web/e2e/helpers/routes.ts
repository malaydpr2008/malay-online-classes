// Slice 016a (contracts/review.md § Route list): every public route of the visual refresh, grouped as the Owner
// reviews them. Shared by the axe sweep (e2e/ui-a11y.spec.ts) and the screenshot tool (e2e/tools/ui-shots.ts).
// Paths are English; each is also visited under /hi.

export type Group =
  "preview" | "home-shell" | "learning" | "engage" | "account" | "states" | "institute" | "blog" | "layout";

/** What a route needs before it can render: nothing, a signed-in learner, a brand-new account, or dev routes. */
export type Needs = "none" | "learner" | "newAccount" | "devRoutes";

/** An interaction to perform before capturing (open a menu, a dialog…). */
export type Prepare = "menu" | "accountMenu" | "search" | "slowNetwork";

export type Route = { path: string; group: Group; needs: Needs; prepare?: Prepare; name?: string };

export const ALL_ROUTES: Route[] = [
  { path: "/dev/ui", group: "preview", needs: "devRoutes" },
  { path: "/dev/blocks", group: "preview", needs: "devRoutes" },

  { path: "/", group: "home-shell", needs: "none" },
  { path: "/", group: "home-shell", needs: "none", prepare: "menu", name: "menu" },
  { path: "/", group: "home-shell", needs: "learner", prepare: "accountMenu", name: "account-menu" },
  { path: "/about", group: "home-shell", needs: "none" },
  { path: "/contact", group: "home-shell", needs: "none" },
  { path: "/legal/privacy", group: "home-shell", needs: "none" },

  { path: "/courses", group: "learning", needs: "none" },
  { path: "/courses?subject=mathematics", group: "learning", needs: "none", name: "courses-filtered" },
  { path: "/subjects/mathematics", group: "learning", needs: "none" },
  { path: "/paths", group: "learning", needs: "none" },
  { path: "/paths/first-steps", group: "learning", needs: "none" },
  { path: "/courses/algebra-basics", group: "learning", needs: "none" },
  { path: "/masterclass/thinking-with-shapes", group: "learning", needs: "none" },
  { path: "/courses/algebra-basics/what-is-a-variable", group: "learning", needs: "none" },
  { path: "/courses/shapes-on-video/shapes-video", group: "learning", needs: "none" },
  { path: "/me/learning", group: "learning", needs: "learner" },

  { path: "/answers", group: "engage", needs: "none" },
  { path: "/answers/demo-q01", group: "engage", needs: "none" },
  { path: "/answers/ask", group: "engage", needs: "learner" },
  { path: "/me/questions", group: "engage", needs: "learner" },
  { path: "/", group: "engage", needs: "none", prepare: "search", name: "search-dialog" },
  { path: "/search?q=algebra", group: "engage", needs: "none", name: "search-results" },
  { path: "/donate", group: "engage", needs: "none" },
  { path: "/donate/tell-us", group: "engage", needs: "none" },

  { path: "/blog", group: "blog", needs: "none" },
  { path: "/blog/page/2", group: "blog", needs: "none" },
  { path: "/blog/category/maths", group: "blog", needs: "none" },
  { path: "/blog/author/asha-verma", group: "blog", needs: "none" },
  { path: "/blog/how-to-study-maths", group: "blog", needs: "none" },
  { path: "/blog/a-tour-of-article-blocks", group: "blog", needs: "none" },
  { path: "/blog/hindi-padhne-ki-aadat", group: "blog", needs: "none" },

  { path: "/auth/login", group: "account", needs: "none" },
  { path: "/auth/signup", group: "account", needs: "none" },
  { path: "/auth/verify", group: "account", needs: "none" },
  { path: "/auth/reset", group: "account", needs: "none" },
  { path: "/auth/error", group: "account", needs: "none" },
  // 026g: the plain screen another site's sign-in shows (no header, footer or tab bar)
  {
    path: "/auth/login?next=%2Fidentity%2Fo%2Fauthorize%3Fclient_id%3Ddevsite%26response_type%3Dcode",
    group: "account",
    needs: "none",
    name: "auth-login-site",
  },
  { path: "/me", group: "account", needs: "learner" },
  { path: "/me/security", group: "account", needs: "learner" },
  { path: "/me/privacy", group: "account", needs: "learner" },
  { path: "/me/welcome", group: "account", needs: "learner" },
  { path: "/me/telegram", group: "account", needs: "learner" },
  { path: "/institute/work", group: "account", needs: "learner" }, // slice 024
  { path: "/institute/for-institutes", group: "account", needs: "none" },

  // slice 017 (the CI stack publishes a generated gallery sample: seed_cms --gallery-sample)
  { path: "/institute", group: "institute", needs: "none" },
  { path: "/institute", group: "institute", needs: "none", prepare: "menu", name: "menu" },
  { path: "/institute/gallery", group: "institute", needs: "none" },

  // slice 018a (the CI stack publishes a sample built from every layout tool: seed_cms --layout-sample)
  { path: "/landing-sample", group: "layout", needs: "none" },
  { path: "/landing-sample/more", group: "layout", needs: "none" },

  { path: "/me/learning", group: "states", needs: "newAccount", name: "learning-empty" },
  { path: "/search?q=zzzzqx", group: "states", needs: "none", name: "search-empty" },
  { path: "/courses?subject=mathematics&tag=no-such-tag", group: "states", needs: "none", name: "catalog-empty" },
  { path: "/no-such-page", group: "states", needs: "none", name: "not-found" },
  {
    path: "/courses/algebra-basics/what-is-a-variable",
    group: "states",
    needs: "none",
    prepare: "slowNetwork",
    name: "loading",
  },
];

export const GROUPS: Group[] = [
  "preview",
  "home-shell",
  "learning",
  "engage",
  "account",
  "states",
  "institute",
  "blog",
  "layout",
];

export const routesFor = (group: Group) => ALL_ROUTES.filter((route) => route.group === group);

/** A file-name-safe slug: the route's name, or its path. */
export const slug = (route: Route) =>
  route.name ??
  (route.path
    .replace(/^\//, "")
    .replace(/[^a-z0-9]+/gi, "-")
    .replace(/-+$/, "") ||
    "home");

export const localized = (path: string, locale: "en" | "hi") =>
  locale === "en" ? path : `/hi${path === "/" ? "" : path}`;
