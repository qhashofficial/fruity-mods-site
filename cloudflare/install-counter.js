// Cloudflare Worker on fruitymods.com/install and fruitymods.com/stats.
// /install: passes the installer through from GitHub Pages unchanged and, for each run from Terminal (curl), adds one
// to that day's count for the visitor's country. Only "YYYY-MM-DD:CC" counters are kept: no IP address, no user agent,
// nothing that identifies a person.
// /stats?key=…: the counters as JSON, for whoever knows STATS_KEY (a secret set in the Worker's settings).
// Bindings: INSTALLS (a KV namespace), STATS_KEY (a secret).
export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);

    if (url.pathname === "/stats") {
      if (!env.STATS_KEY || url.searchParams.get("key") !== env.STATS_KEY) return new Response("Not found", { status: 404 });
      const counts = {};
      let cursor;
      do {
        const page = await env.INSTALLS.list({ cursor });
        for (const k of page.keys) counts[k.name] = k.metadata?.n ?? 0;
        cursor = page.list_complete ? undefined : page.cursor;
      } while (cursor);
      const byCountry = {}, byDay = {};
      for (const [k, n] of Object.entries(counts)) {
        const [day, country] = k.split(":");
        byCountry[country] = (byCountry[country] ?? 0) + n;
        byDay[day] = (byDay[day] ?? 0) + n;
      }
      const total = Object.values(counts).reduce((a, b) => a + b, 0);
      return Response.json({ total, byCountry, byDay, counts });
    }

    const response = await fetch(request); // a Worker's request to its own route goes to the origin (GitHub Pages)
    const fromTerminal = (request.headers.get("user-agent") ?? "").startsWith("curl/");
    if (url.pathname === "/install" && request.method === "GET" && response.ok && fromTerminal) {
      const key = `${new Date().toISOString().slice(0, 10)}:${request.cf?.country ?? "XX"}`;
      // Read, then write: two installs in the same second may count as one, which is fine at this volume.
      ctx.waitUntil(env.INSTALLS.getWithMetadata(key).then(({ metadata }) => {
        const n = (metadata?.n ?? 0) + 1;
        return env.INSTALLS.put(key, String(n), { metadata: { n } });
      }));
    }
    return response;
  },
};
