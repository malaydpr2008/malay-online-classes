# ADR-0003 · Cloudflare Tunnel for public exposure
- **Status:** Accepted · 2026-11-02

## Context
The site runs on a home server, which may have a dynamic IP and an ISP-managed router.

## Decision
Use `cloudflared` (Cloudflare Tunnel) → Caddy. No ports are opened on the router. DNS and TLS are
handled by Cloudflare. Static assets and images are cached at the edge.

## Consequences
+ The home IP stays hidden, with DDoS protection, free TLS and caching of static assets.
− **100 MB request body limit** on the free plan, so large uploads must use tus chunking (≤ 50 MB per chunk).
− Depends on Cloudflare. If it is ever needed, Caddy can serve directly with Let's Encrypt.
