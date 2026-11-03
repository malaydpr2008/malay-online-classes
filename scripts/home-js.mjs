// Sums the gzipped size of the scripts a page loads (≈ Lighthouse resource-summary:script:size).
// Usage: node scripts/home-js.mjs http://127.0.0.1:3101/
import { gzipSync } from "node:zlib";
const url = process.argv[2] ?? "http://127.0.0.1:3101/";
const html = await (await fetch(url)).text();
const srcs = [...html.matchAll(/<script[^>]+src="([^"]+)"/g)].map((m) => new URL(m[1], url).href);
let total = 0;
for (const src of new Set(srcs)) total += gzipSync(Buffer.from(await (await fetch(src)).arrayBuffer())).length;
console.log(`${url} scripts=${new Set(srcs).size} gzip=${total} B`);
