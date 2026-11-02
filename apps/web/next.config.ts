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

const nextConfig: NextConfig = {
  output: "standalone",
  typedRoutes: true,
  poweredByHeader: false,
  reactStrictMode: true,
  allowedDevOrigins: devOrigins,
  experimental: {
    // Inline the (small, ~7 KB gz) stylesheet into the HTML: on slow mobile networks the separate
    // render-blocking CSS request competed with the JS chunks and delayed first paint by ~0.7 s.
    inlineCss: true,
  },
};

export default withNextIntl(nextConfig);
