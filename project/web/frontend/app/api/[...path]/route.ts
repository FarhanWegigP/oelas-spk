// Proxy /api/* ke backend.
// Lokal: ke http://127.0.0.1:8000. Di Vercel: ke BACKEND_URL (domain ngrok tetap milik laptop).
import type { NextRequest } from "next/server";

const BACKEND = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

async function teruskan(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  const { path } = await ctx.params;
  const tujuan = `${BACKEND}/api/${path.map(encodeURIComponent).join("/")}${req.nextUrl.search}`;
  try {
    const r = await fetch(tujuan, {
      method: req.method,
      headers: {
        "Content-Type": req.headers.get("content-type") ?? "application/json",
        "ngrok-skip-browser-warning": "1", // tanpa ini ngrok gratis membalas halaman peringatan HTML
      },
      body: req.method === "GET" || req.method === "HEAD" ? undefined : await req.text(),
      cache: "no-store",
      signal: AbortSignal.timeout(12000),
    });
    // ngrok membalas halaman error HTML (header ngrok-error-code) kalau laptop/tunnel mati
    if (r.headers.get("ngrok-error-code")) {
      return Response.json({ detail: "Server analisis sedang offline." }, { status: 503 });
    }
    return new Response(r.body, {
      status: r.status,
      headers: { "Content-Type": r.headers.get("content-type") ?? "application/json" },
    });
  } catch (e) {
    const sebab = e instanceof Error ? `${e.name}: ${e.message} ${String((e as { cause?: unknown }).cause ?? "")}` : "";
    console.error("proxy gagal", tujuan, sebab);
    return Response.json({ detail: "Server analisis tidak dapat dihubungi." }, { status: 503 });
  }
}

export const GET = teruskan;
export const POST = teruskan;
