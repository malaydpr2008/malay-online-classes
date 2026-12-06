import path from "node:path";
import type { NextConfig } from "next";
import createNextIntlPlugin from "next-intl/plugin";

const withNextIntl = createNextIntlPlugin({
  requestConfig: "./src/i18n/request.ts",
  experimental: {
    // ICU messages are compiled at build time, so the ICU parser never ships to the browser (~17 KB gz).
    messages: { format: "json", path: "./messages", locales: "infer", precompile: true },
  },
});

// In dev the browser reaches Next through the Caddy router (e.g. 127.0.0.1:8080 or the server's LAN
// address). Next blocks cross-origin access to its dev resources (HMR, chunks) unless allowed here.
const devOrigins = ["localhost", "127.0.0.1"];
try {
  const site = new URL(process.env.NEXT_PUBLIC_SITE_URL ?? "");
  if (!devOrigins.includes(site.hostname)) devOrigins.push(site.hostname);
} catch {
  // no/invalid NEXT_PUBLIC_SITE_URL: loopback only
}

// The dev status badge is chosen at build time: with the flag off, "@moc/dev-status" resolves to a
// no-op, so production bundles contain neither the badge nor the API client it uses.
const devStatusModule =
  process.env.NEXT_PUBLIC_SHOW_DEV_STATUS === "true"
    ? "./src/components/shell/DevStatus.tsx"
    : "./src/components/shell/DevStatusOff.tsx";

const nextConfig: NextConfig = {
  output: "standalone",
  // typedRoutes is off: navigation goes through next-intl's locale-aware Link (not checked by it),
  // and it rejects plain paths like "/" because every page lives under app/[locale].
  poweredByHeader: false,
  reactStrictMode: true,
  allowedDevOrigins: devOrigins,
  // Indexing is a build-time decision (slice 008, R9): inlined so robots.txt, rendered at runtime in the
  // standalone server, agrees with the X-Robots-Tag header below (the runtime image has no build args).
  env: { SEO_INDEXABLE: process.env.SEO_INDEXABLE === "true" ? "true" : "false" },
  // workspace package shipped as TypeScript source
  transpilePackages: ["@moc/api-client"],
  turbopack: { resolveAlias: { "@moc/dev-status": devStatusModule } },
  webpack: (config) => {
    config.resolve.alias["@moc/dev-status"] = path.resolve(process.cwd(), devStatusModule);
    return config;
  },
  // The video embed page may only be framed by our own pages (004 research R7).
  async headers() {
    return [
      { source: "/embed/:path*", headers: [{ key: "Content-Security-Policy", value: "frame-ancestors 'self'" }] },
      // Dev and staging builds are never indexed (slice 008, research R9); robots.txt says the same.
      // Pages only: on /_next/ assets the header would only add bytes to every script and style.
      ...(process.env.SEO_INDEXABLE === "true"
        ? []
        : [{ source: "/((?!_next/).*)", headers: [{ key: "X-Robots-Tag", value: "noindex, nofollow" }] }]),
    ];
  },
  // Without a router in front (`next start` for local E2E/Lighthouse and the CI Lighthouse job), course
  // covers under /media/ are fetched from MEDIA_ORIGIN; behind Caddy (dev, CI E2E, prod) this is unset.
  async rewrites() {
    const origin = process.env.MEDIA_ORIGIN;
    // blog feeds (018 US4): the proxy skips paths with a dot, so these reach the route handler
    const feeds = [
      { source: "/blog/feed.xml", destination: "/feeds/blog/en" },
      { source: "/hi/blog/feed.xml", destination: "/feeds/blog/hi" },
    ];
    return {
      beforeFiles: [...feeds, ...(origin ? [{ source: "/media/:path*", destination: `${origin}/media/:path*` }] : [])],
    };
  },
  experimental: {
    // Inline the (small, ~7 KB gz) stylesheet into the HTML: on slow mobile networks the separate
    // render-blocking CSS request competed with the JS chunks and delayed first paint by ~0.7 s.
    inlineCss: true,
    // The dev VM builds on a virtiofs share, where Turbopack can't mmap its persistent cache ("No such device").
    // CI and the Docker images build from scratch anyway, so the cache never helped them (slice 018a).
    turbopackFileSystemCacheForBuild: false,
  },
};

export default withNextIntl(nextConfig);
