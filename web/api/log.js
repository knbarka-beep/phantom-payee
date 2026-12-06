import { neon } from "@neondatabase/serverless";
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const INVOICE = /^[A-Za-z0-9-]{1,32}$/;
const TOOLS = /^[a-z_]+(\+[a-z_]+)*$/;
export default {
  async fetch(request) {
    if (request.method !== "POST") return new Response(null, { status: 405 });
    if (Number(request.headers.get("content-length") || 0) > 2000) return new Response(null, { status: 413 });
    let b;
    try { b = await request.json(); } catch { return new Response(null, { status: 400 }); }
    const ok = b && UUID.test(b.session) && Number.isInteger(b.day) && b.day >= 1 && b.day <= 4
      && INVOICE.test(b.invoice_id) && typeof b.tools_used === "string" && b.tools_used.length <= 40 && TOOLS.test(b.tools_used)
      && (b.decision === "pay" || b.decision === "reject") && typeof b.correct === "boolean";
    if (!ok) return new Response(null, { status: 400 });
    if (!process.env.DATABASE_URL) return new Response(null, { status: 503 });
    try {
      const sql = neon(process.env.DATABASE_URL);
      await sql`insert into decisions (session, day, invoice_id, tools_used, decision, correct)
                values (${b.session}, ${b.day}, ${b.invoice_id}, ${b.tools_used}, ${b.decision}, ${b.correct})`;
      return new Response(null, { status: 204 });
    } catch { return new Response(null, { status: 500 }); }
  },
};
