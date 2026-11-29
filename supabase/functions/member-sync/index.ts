// member-sync (PREVIEW feature, 2026-11-29)
// Subscription / membership businesses: reads each connected business's OWN Stripe subscriptions
// (Stripe Connect, read_only scope; the same trusted-account rule as platform-sync) and keeps
// member_subscriptions up to date, so Clicktide can tell cancelled / cancelling / paused /
// active members apart instead of treating a monthly payment as a visit.
//
//   POST {action:"sync"}       owner JWT       -> syncs that owner's Stripe (max 6 per hour)
//   POST {action:"sync_all"}   x-clicktide-cron-key -> every active Stripe connection (oldest first, 25 per run)
//   POST {action:"self_check"} x-clicktide-cron-key -> config check
//
// Read-only toward Stripe. Never reads invoices, cards or payment details: only membership status
// and plan price. A failed card counts as still a member (that's between the business and its member).
// Writes only member_subscriptions (server-only table). Does not create customers.
import { mapSub, matcher } from "./map.js";

const supabaseUrl = Deno.env.get("SUPABASE_URL") || "https://hmihfncvahsdlmefyxyg.supabase.co";
const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") || "";
const stripeKey = Deno.env.get("STRIPE_SECRET_KEY") || "";
const MAX_PAGES = 20; // 2,000 subscriptions per business per run
const ALL_PER_RUN = 25;

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type, x-clicktide-cron-key",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (b: unknown, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { ...cors, "Content-Type": "application/json" } });
type J = Record<string, any>;

async function rest(path: string, init: RequestInit = {}) {
  const r = await fetch(`${supabaseUrl}${path}`, {
    ...init,
    headers: { apikey: serviceRoleKey, Authorization: `Bearer ${serviceRoleKey}`, "Content-Type": "application/json", ...(init.headers || {}) },
    signal: AbortSignal.timeout(15000),
  });
  const t = await r.text();
  if (!r.ok) throw new Error(`db ${r.status} ${t.slice(0, 120)}`);
  return t ? JSON.parse(t) : null;
}
async function authedUserId(req: Request) {
  const a = req.headers.get("authorization") || "";
  if (!a.toLowerCase().startsWith("bearer ") || a.slice(7).split(".").length !== 3) return "";
  try {
    const r = await fetch(`${supabaseUrl}/auth/v1/user`, { headers: { apikey: serviceRoleKey, Authorization: a }, signal: AbortSignal.timeout(6000) });
    return r.ok ? String((await r.json())?.id || "") : "";
  } catch { return ""; }
}
async function internalKey() {
  try { return String(await rest("/rest/v1/rpc/clicktide_internal_key", { method: "POST", body: "{}" }) || ""); } catch { return ""; }
}
function safeEqual(a: string, b: string) {
  if (!a || !b || a.length !== b.length) return false;
  let m = 0;
  for (let i = 0; i < a.length; i++) m |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return m === 0;
}
async function underLimit(bucket: string, windowSeconds: number, max: number) {
  try {
    const r = await rest("/rest/v1/rpc/clicktide_rate_limit_hit", { method: "POST", body: JSON.stringify({ p_bucket: bucket, p_window_seconds: windowSeconds, p_max: max }) });
    return r === true;
  } catch { return false; }
}

// Same rule as platform-sync: the platform key reads any connected account, so the
// Stripe-Account header may only carry an id that stripe-oauth-callback stored.
function trustedAccount(c: J) {
  const id = String(c?.merchant_id || "");
  return /^acct_[A-Za-z0-9]+$/.test(id) && (c?.raw_response || {}).stripe_user_id === id;
}

async function stripeSubs(acct: string) {
  const out: J[] = [];
  let after = "";
  for (let page = 0; page < MAX_PAGES; page++) {
    const u = new URL("https://api.stripe.com/v1/subscriptions");
    u.searchParams.set("status", "all");
    u.searchParams.set("limit", "100");
    u.searchParams.append("expand[]", "data.customer");
    if (after) u.searchParams.set("starting_after", after);
    const r = await fetch(u, { headers: { Authorization: `Bearer ${stripeKey}`, "Stripe-Account": acct }, signal: AbortSignal.timeout(20000) });
    if (!r.ok) throw new Error(`stripe subscriptions ${r.status}`);
    const d = await r.json();
    const rows = Array.isArray(d?.data) ? d.data : [];
    out.push(...rows);
    if (!d?.has_more || !rows.length) return { subs: out, complete: true };
    after = String(rows[rows.length - 1].id);
  }
  return { subs: out, complete: false };
}

async function customersOf(userId: string) {
  const all: J[] = [];
  for (let off = 0; off < 50000; off += 1000) {
    const rows = await rest(`/rest/v1/customers?user_id=eq.${userId}&select=id,email,phone&order=id.asc&limit=1000&offset=${off}`, { headers: { Prefer: "count=none" } });
    all.push(...(rows || []));
    if (!rows || rows.length < 1000) break;
  }
  return all;
}

async function syncUser(userId: string) {
  const conns = await rest(`/rest/v1/platform_connections?user_id=eq.${userId}&platform=eq.stripe&is_active=eq.true&select=merchant_id,raw_response&limit=3`);
  const conn = (conns || []).find(trustedAccount);
  if (!conn) return { ok: false, reason: "no_stripe" };
  const { subs, complete } = await stripeSubs(String(conn.merchant_id));
  const match = matcher(await customersOf(userId));
  let matched = 0;
  const rows = subs.map((s) => {
    const cid = match(s.customer);
    if (cid) matched++;
    return mapSub(s, userId, cid);
  });
  for (let i = 0; i < rows.length; i += 500) {
    await rest("/rest/v1/member_subscriptions?on_conflict=user_id,platform,subscription_id", {
      method: "POST",
      headers: { Prefer: "resolution=merge-duplicates,return=minimal" },
      body: JSON.stringify(rows.slice(i, i + 500)),
    });
  }
  return { ok: true, subscriptions: rows.length, matched, unmatched: rows.length - matched, complete };
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return json({ error: "Method not allowed" }, 405);
  if (!serviceRoleKey) return json({ error: "Server is not configured" }, 500);
  const body = await req.json().catch(() => ({})) as { action?: string };
  const action = String(body.action || "");

  if (action === "self_check" || action === "sync_all") {
    const ck = req.headers.get("x-clicktide-cron-key") || "";
    if (!ck || !safeEqual(ck, await internalKey())) return json({ error: "forbidden" }, 403);
    if (action === "self_check") return json({ ok: !!stripeKey, stripe_key_set: !!stripeKey });
    if (!stripeKey) return json({ ok: false, error: "stripe key missing" }, 503);
    const conns = await rest(`/rest/v1/platform_connections?platform=eq.stripe&is_active=eq.true&select=user_id&order=last_synced_at.asc.nullsfirst&limit=${ALL_PER_RUN}`);
    const results: J[] = [];
    for (const c of conns || []) {
      try { results.push({ user: String(c.user_id).slice(0, 8), ...(await syncUser(String(c.user_id))) }); }
      catch (e) { console.error("member-sync", String(c.user_id).slice(0, 8), String(e)); results.push({ user: String(c.user_id).slice(0, 8), ok: false }); }
    }
    return json({ ok: true, businesses: results.length, results });
  }

  if (action !== "sync") return json({ error: "Unknown action" }, 400);
  const userId = await authedUserId(req);
  if (!userId) return json({ error: "Please sign in first." }, 401);
  if (!stripeKey) return json({ error: "Stripe isn't switched on yet." }, 503);
  if (!(await underLimit(`member-sync:user:${userId}`, 3600, 6))) return json({ error: "Synced recently. Try again later." }, 429);
  try {
    return json(await syncUser(userId));
  } catch (e) {
    console.error("member-sync", userId.slice(0, 8), String(e));
    return json({ error: "Couldn't read your Stripe members right now." }, 502);
  }
});
