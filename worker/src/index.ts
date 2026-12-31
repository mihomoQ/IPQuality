const HIT_SQL = `
  INSERT INTO runs (id, day, daily, total)
  VALUES (1, date('now', '+8 hours'), 1, 1)
  ON CONFLICT(id) DO UPDATE SET
    daily = CASE
      WHEN runs.day = excluded.day THEN runs.daily + 1
      ELSE 1
    END,
    day = excluded.day,
    total = runs.total + 1
  RETURNING daily, total
`;

export default {
  async fetch(req, env): Promise<Response> {
    const { pathname, search } = new URL(req.url);

    if (pathname !== "/hit" || search) {
      return new Response(null, { status: 404 });
    }

    if (req.method !== "POST") {
      return new Response(null, {
        status: 405,
        headers: { Allow: "POST" },
      });
    }

    if (req.headers.get("X-IPQuality") !== "1") {
      return new Response(null, { status: 403 });
    }

    try {
      const { success } = await env.LIMIT.limit({ key: "hit" });
      if (!success) {
        return new Response(null, { status: 429 });
      }

      const row = await env.DB.prepare(HIT_SQL).first<{
        daily: number;
        total: number;
      }>();
      if (!row) {
        throw new Error("missing counter row");
      }

      return Response.json([row.daily, row.total], {
        headers: { "Cache-Control": "no-store" },
      });
    } catch {
      console.error(JSON.stringify({ event: "counter_unavailable", status: 503 }));
      return new Response(null, { status: 503 });
    }
  },
} satisfies ExportedHandler<Env>;
