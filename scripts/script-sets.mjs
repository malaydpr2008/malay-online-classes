// Lists the scripts each page loads (slice 010 spike, research R1): for proving a change adds no JS to a
// page, compare two runs' output. Usage: node scripts/script-sets.mjs http://127.0.0.1:3100 /,/courses > out.json
const [base = "http://127.0.0.1:3100", list = "/"] = process.argv.slice(2);
const result = {};
for (const page of list.split(",")) {
  const html = await (await fetch(base + page)).text();
  result[page] = [...new Set([...html.matchAll(/<script[^>]+src="([^"]+)"/g)].map((m) => m[1]))].sort();
}
console.log(JSON.stringify(result, null, 2));
