// instagram-connect (PREVIEW, 2026-11-29)
// "Connect Instagram" for the automatic welcome-back mailer: the owner logs in through Meta
// (Instagram API with Unified Login, config "Clicktide - read photos", permission instagram_basic only),
// and Clicktide copies the business's own recent photos so the mailer and postcard can use them.
//
//   POST {action:"start", return_to}   owner JWT -> {url}   Meta login page (single-use state, 10 min)
//   GET  /callback?code&state                    -> 302 back to the dashboard (?ig=connected | ?ig=error)
//   POST {action:"status"}             owner JWT -> {connected, username, scan}
//   POST {action:"disconnect"}         owner JWT -> deletes the connection and the copied photo list
//   POST /deauthorize, /data-deletion  Meta signed_request (HMAC-SHA256 with the app secret)
//   POST {action:"self_check"}         x-clicktide-cron-key -> checks the app secret with Meta
//
// No Meta token is stored: it is used once, in memory, during the callback and then dropped.
// The photos are copied to Cloudinary (Instagram's own links expire) and listed in site_scans under
// "instagram:<id>", the same shape as a website scan, so the mailer, photo checks and sharpening reuse it.
const supabaseUrl = Deno.env.get("SUPABASE_URL") || "https://hmihfncvahsdlmefyxyg.supabase.co";
const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") || "";
const anthropicKey = Deno.env.get("ANTHROPIC_API_KEY") || "";
const appSecret = (Deno.env.get("META_APP_SECRET") || "").trim();
const APP_ID = "1457046206603067";
const CONFIG_ID = "1174611168593934";
const GRAPH = "https://graph.facebook.com/" + (Deno.env.get("META_GRAPH_VERSION") || "v24.0");
const FN = `${supabaseUrl}/functions/v1/instagram-connect`;
const REDIRECT_URI = `${FN}/callback`;
const STATE_TTL_MS = 10 * 60 * 1000;
const RETURN_OK = /^https:\/\/(goclicktide\.com|www\.goclicktide\.com|([a-z0-9-]+\.)?clicktide-app\.pages\.dev)$/;
const DEFAULT_RETURN = "https://goclicktide.com";
const MAX_PHOTOS = 12;

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type, x-clicktide-cron-key",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (b: unknown, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { ...cors, "Content-Type": "application/json" } });

async function rest(path: string, init: RequestInit = {}) {
  const r = await fetch(`${supabaseUrl}${path}`, {
    ...init,
    headers: { apikey: serviceRoleKey, Authorization: `Bearer ${serviceRoleKey}`, "Content-Type": "application/json", ...(init.headers || {}) },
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
function randomHex(bytes: number) {
  const a = new Uint8Array(bytes);
  crypto.getRandomValues(a);
  return Array.from(a, (b) => b.toString(16).padStart(2, "0")).join("");
}
async function hex(algo: "SHA-1" | "SHA-256", s: string) {
  const b = await crypto.subtle.digest(algo, new TextEncoder().encode(s));
  return Array.from(new Uint8Array(b)).map((x) => x.toString(16).padStart(2, "0")).join("");
}
async function hmac(key: string, msg: string) {
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(key), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return new Uint8Array(await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(msg)));
}
const toHex = (b: Uint8Array) => Array.from(b).map((x) => x.toString(16).padStart(2, "0")).join("");
async function underLimit(bucket: string, windowSeconds: number, max: number) {
  try {
    const r = await rest("/rest/v1/rpc/clicktide_rate_limit_hit", { method: "POST", body: JSON.stringify({ p_bucket: bucket, p_window_seconds: windowSeconds, p_max: max }) });
    return r === true;
  } catch { return true; }
}
function cleanReturn(v: unknown) {
  try { const o = new URL(String(v || "")).origin; return RETURN_OK.test(o) ? o : DEFAULT_RETURN; } catch { return DEFAULT_RETURN; }
}
const back = (origin: string, status: string) => new Response(null, { status: 302, headers: { Location: `${origin}/?ig=${status}`, "Cache-Control": "no-store" } });

// ---------- Meta Graph (token stays in memory) ----------
async function graph(path: string, token: string, params: Record<string, string> = {}) {
  const u = new URL(GRAPH + path);
  for (const [k, v] of Object.entries(params)) u.searchParams.set(k, v);
  u.searchParams.set("access_token", token);
  u.searchParams.set("appsecret_proof", toHex(await hmac(appSecret, token)));
  const r = await fetch(u, { signal: AbortSignal.timeout(15000) });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(`graph ${r.status} ${String(d?.error?.message || "").slice(0, 160)}`);
  return d;
}
async function exchangeCode(code: string) {
  const u = new URL(GRAPH + "/oauth/access_token");
  u.searchParams.set("client_id", APP_ID);
  u.searchParams.set("client_secret", appSecret);
  u.searchParams.set("redirect_uri", REDIRECT_URI);
  u.searchParams.set("code", code);
  const r = await fetch(u, { signal: AbortSignal.timeout(15000) });
  const d = await r.json().catch(() => ({}));
  if (!r.ok || !d?.access_token) throw new Error(`token ${r.status} ${String(d?.error?.message || "").slice(0, 160)}`);
  return String(d.access_token);
}

// ---------- Cloudinary copy (Instagram links expire) ----------
function cloudinaryCfg() {
  const key = (Deno.env.get("CLOUDINARY_API_KEY") || "").trim();
  const secret = (Deno.env.get("CLOUDINARY_API_SECRET") || "").trim();
  const cloud = (Deno.env.get("CLOUDINARY_CLOUD_NAME") || "").trim();
  return key && secret && /^[a-z0-9_-]+$/i.test(cloud) ? { key, secret, cloud } : null;
}
async function copyPhoto(src: string, id: string) {
  const cfg = cloudinaryCfg();
  if (!cfg) return null;
  const host = (() => { try { return new URL(src).hostname; } catch { return ""; } })();
  if (!/(^|\.)(cdninstagram\.com|fbcdn\.net)$/i.test(host)) return null; // only Instagram's own photo hosts
  const ts = Math.floor(Date.now() / 1000);
  const params: Record<string, string> = { folder: "instagram", overwrite: "false", public_id: (await hex("SHA-256", "ig|" + id)).slice(0, 24), timestamp: String(ts) };
  const toSign = Object.keys(params).sort().map((k) => `${k}=${params[k]}`).join("&") + cfg.secret;
  const form = new FormData();
  form.set("file", src);
  for (const [k, v] of Object.entries(params)) form.set(k, v);
  form.set("api_key", cfg.key);
  form.set("signature", await hex("SHA-1", toSign));
  try {
    const r = await fetch(`https://api.cloudinary.com/v1_1/${encodeURIComponent(cfg.cloud)}/image/upload`, { method: "POST", body: form, signal: AbortSignal.timeout(30000) });
    const u = await r.json().catch(() => ({}));
    if (!r.ok || !u?.secure_url) { console.log("ig copy failed", r.status, String(u?.error?.message || "").slice(0, 120)); return null; }
    return { url: String(u.secure_url), w: Number(u.width) || 0, h: Number(u.height) || 0 };
  } catch { return null; }
}

// ---------- same photo checks as the website scan ----------
const KINDS = ["interior", "exterior", "product", "food", "drink", "service", "people_closeup", "people_far", "logo", "graphic_or_text", "other"];
const PHOTO_PROMPT = (name: string) => `This photo is from the Instagram account of a small business called "${name}". Reply with ONLY one JSON object:
{"kind": one of "interior","exterior","product","food","drink","service","people_closeup","people_far","logo","graphic_or_text","other",
 "looks_stock": boolean (true ONLY if clearly generic stock: a watermark, a model shoot unrelated to this business, or a scene obviously not this business),
 "faces_closeup": boolean (a person's face is large and recognizable),
 "has_overlay": boolean (true if text, a graphic, a logo, a pattern or a frame was added on top of the photo),
 "cover_score": 0-10 (how well it would work as a big cover photo for this business; 0 for logos/graphics/text)}`;
async function classify(url: string, name: string) {
  if (!anthropicKey) return null;
  try {
    const r = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-api-key": anthropicKey, "anthropic-version": "2023-06-01" },
      body: JSON.stringify({ model: "claude-haiku-5-5", max_tokens: 2500, messages: [{ role: "user", content: [{ type: "image", source: { type: "url", url } }, { type: "text", text: PHOTO_PROMPT(name) }] }] }),
      signal: AbortSignal.timeout(25000),
    });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) { console.log("ig classify", r.status, String(d?.error?.message || "").slice(0, 120)); return null; }
    const text = (d?.content || []).filter((c: { type: string }) => c.type === "text").map((c: { text: string }) => c.text).join("");
    const m = text.match(/\{[\s\S]*\}/);
    return m ? JSON.parse(m[0]) : null;
  } catch { return null; }
}
const str = (v: unknown, n: number) => (typeof v === "string" || typeof v === "number" ? String(v) : "").replace(/[\u0000-\u001f]/g, " ").trim().slice(0, n);

// ---------- the import ----------
async function importInstagram(token: string) {
  const me = await graph("/me", token, { fields: "id,client_business_id" }).catch(() => ({}));
  const accts = await graph("/me/assigned_instagram_accounts", token, { fields: "id,username" });
  const acct = Array.isArray(accts?.data) ? accts.data[0] : null;
  if (!acct?.id) throw new Error("no_instagram_account");
  const igId = String(acct.id);
  const prof = await graph(`/${igId}`, token, { fields: "username,name,profile_picture_url,website,biography" }).catch(() => ({}));
  const media = await graph(`/${igId}/media`, token, { fields: "id,media_type,media_url,thumbnail_url,permalink,timestamp,children{id,media_type,media_url}", limit: "40" });
  // still images only: single photos, and the photos inside carousels
  const pics: { id: string; url: string; permalink: string }[] = [];
  for (const m of Array.isArray(media?.data) ? media.data : []) {
    if (m?.media_type === "IMAGE" && m.media_url) pics.push({ id: String(m.id), url: String(m.media_url), permalink: String(m.permalink || "") });
    else if (m?.media_type === "CAROUSEL_ALBUM") {
      for (const c of Array.isArray(m?.children?.data) ? m.children.data : []) {
        if (c?.media_type === "IMAGE" && c.media_url) pics.push({ id: String(c.id), url: String(c.media_url), permalink: String(m.permalink || "") });
      }
    }
    if (pics.length >= MAX_PHOTOS * 2) break;
  }
  const name = str(prof?.name, 80) || str(prof?.username || acct.username, 80);
  // copy 3 at a time (Instagram's links expire), then check each copy like a website photo
  const copied: { url: string; w: number; h: number; permalink: string }[] = [];
  for (let i = 0; i < pics.length && copied.length < MAX_PHOTOS; i += 3) {
    const got = await Promise.all(pics.slice(i, i + 3).map((p) => copyPhoto(p.url, p.id).then((c) => (c ? { ...c, permalink: p.permalink } : null))));
    for (const g of got) if (g && copied.length < MAX_PHOTOS) copied.push(g);
  }
  const checks: (Record<string, unknown> | null)[] = [];
  for (let i = 0; i < copied.length; i += 4) checks.push(...await Promise.all(copied.slice(i, i + 4).map((p) => classify(p.url, name))));
  const photos = copied.map((p, i) => {
    const a = (checks[i] || {}) as Record<string, unknown>;
    return {
      url: p.url, w: p.w, h: p.h, alt: "", source: "instagram", permalink: p.permalink,
      kind: KINDS.includes(String(a.kind)) ? String(a.kind) : "other",
      stock: false, maybe_stock: !!a.looks_stock, stock_reason: "",
      faces_closeup: !!a.faces_closeup, has_overlay: !!a.has_overlay, unchecked: !checks[i],
      cover_score: typeof a.cover_score === "number" && isFinite(a.cover_score) ? Math.max(0, Math.min(10, a.cover_score)) : 0,
    };
  });
  const logoCopy = prof?.profile_picture_url ? await copyPhoto(String(prof.profile_picture_url), "profile|" + igId) : null;
  const username = str(prof?.username || acct.username, 60);
  let website = "";
  try { const w = new URL(/^https?:\/\//i.test(String(prof?.website || "")) ? String(prof.website) : "https://" + String(prof?.website || "")); if (w.hostname.includes(".")) website = w.origin; } catch { /* none */ }
  const result = {
    ok: true,
    url_key: "instagram:" + igId,
    site: username ? `https://www.instagram.com/${encodeURIComponent(username)}/` : "",
    source: "instagram",
    instagram: { username, website },
    business_name: name || username,
    business_type: "other",
    tagline: str(prof?.biography, 120).split(/\n/)[0] || "",
    facts: [], hours: [], address: "", phone: "", services: [],
    logo: logoCopy ? { url: logoCopy.url, w: logoCopy.w, h: logoCopy.h } : null,
    colors: [], fonts: [],
    photos,
    usable_photos: photos.filter((p) => !p.faces_closeup && !p.has_overlay && !["logo", "graphic_or_text"].includes(p.kind)).length,
    ai_sorted: checks.some(Boolean),
    found: { images_seen: pics.length, probed: copied.length, readable: copied.length, pages: 0, rendered: 0 },
    scanned_at: new Date().toISOString(),
  };
  return { result, igId, username, metaUserId: str((me as Record<string, unknown>)?.id, 40), clientBusinessId: str((me as Record<string, unknown>)?.client_business_id, 40) };
}

// ---------- Meta signed_request (deauthorize / data deletion) ----------
function b64urlDecode(s: string) {
  const p = s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4);
  return Uint8Array.from(atob(p), (c) => c.charCodeAt(0));
}
async function parseSignedRequest(sr: string) {
  const [sig, payload] = String(sr || "").split(".");
  if (!sig || !payload || !appSecret) return null;
  const expected = await hmac(appSecret, payload);
  const got = b64urlDecode(sig);
  if (got.length !== expected.length) return null;
  let diff = 0;
  for (let i = 0; i < got.length; i++) diff |= got[i] ^ expected[i];
  if (diff !== 0) return null;
  try {
    const data = JSON.parse(new TextDecoder().decode(b64urlDecode(payload)));
    return data?.algorithm === "HMAC-SHA256" ? data : null;
  } catch { return null; }
}
// Deletes one copied photo from Cloudinary (only ever our own "instagram/" folder).
async function destroyCopy(url: string) {
  const cfg = cloudinaryCfg();
  if (!cfg) return;
  const m = String(url || "").match(/^https:\/\/res\.cloudinary\.com\/([^/]+)\/image\/upload\/(?:v\d+\/)?(instagram\/[a-f0-9]{24})\.[a-z]+$/i);
  if (!m || m[1] !== cfg.cloud) return;
  const ts = String(Math.floor(Date.now() / 1000));
  const form = new FormData();
  form.set("public_id", m[2]);
  form.set("timestamp", ts);
  form.set("invalidate", "true");
  form.set("api_key", cfg.key);
  form.set("signature", await hex("SHA-1", `invalidate=true&public_id=${m[2]}&timestamp=${ts}` + cfg.secret));
  await fetch(`https://api.cloudinary.com/v1_1/${encodeURIComponent(cfg.cloud)}/image/destroy`, { method: "POST", body: form, signal: AbortSignal.timeout(15000) }).catch(() => {});
}
async function forget(where: string) {
  const rows = await rest(`/rest/v1/instagram_connections?${where}&select=user_id,url_key`, { method: "DELETE", headers: { Prefer: "return=representation" } }).catch(() => []);
  for (const r of Array.isArray(rows) ? rows : []) {
    const s = await rest(`/rest/v1/site_scans?url_key=eq.${encodeURIComponent(r.url_key)}&select=result&limit=1`).catch(() => []);
    const res = Array.isArray(s) && s[0] ? s[0].result : null;
    const urls = [...(Array.isArray(res?.photos) ? res.photos.map((p: { url: string }) => p.url) : []), res?.logo?.url].filter(Boolean);
    for (const u of urls) await destroyCopy(String(u));
    await rest(`/rest/v1/site_scans?url_key=eq.${encodeURIComponent(r.url_key)}`, { method: "DELETE" }).catch(() => {});
  }
  return Array.isArray(rows) ? rows.length : 0;
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  const path = new URL(req.url).pathname.replace(/\/+$/, "");
  if (!serviceRoleKey) return json({ error: "Server is not configured" }, 500);

  // ---- Meta sends the owner back here ----
  if (req.method === "GET" && path.endsWith("/callback")) {
    const q = new URL(req.url).searchParams;
    const state = String(q.get("state") || "");
    if (!/^[0-9a-f]{64}$/.test(state)) return back(DEFAULT_RETURN, "error");
    // single use: the state row is deleted as it is read, before any code is exchanged
    const rows = await rest(
      `/rest/v1/oauth_states?state=eq.${state}&platform=eq.instagram&expires_at=gt.${encodeURIComponent(new Date().toISOString())}` +
        `&created_at=gt.${encodeURIComponent(new Date(Date.now() - STATE_TTL_MS).toISOString())}&select=user_id,metadata`,
      { method: "DELETE", headers: { Prefer: "return=representation" } },
    ).catch(() => []);
    const row = Array.isArray(rows) ? rows[0] : null;
    const origin = cleanReturn(row?.metadata?.return_to);
    if (!row?.user_id) return back(origin, "expired");
    if (q.get("error")) return back(origin, "cancelled");
    const code = String(q.get("code") || "").replace(/#_$/, "");
    if (!code || code.length > 2000 || !appSecret) return back(origin, "error");
    try {
      const token = await exchangeCode(code);
      const imp = await importInstagram(token);
      // the token is not stored anywhere; it goes out of scope here
      await rest("/rest/v1/site_scans?on_conflict=url_key", {
        method: "POST", body: JSON.stringify({ url_key: imp.result.url_key, result: imp.result, created_at: new Date().toISOString() }),
        headers: { Prefer: "resolution=merge-duplicates,return=minimal" },
      });
      await rest("/rest/v1/instagram_connections?on_conflict=user_id", {
        method: "POST",
        body: JSON.stringify({ user_id: row.user_id, ig_user_id: imp.igId, username: imp.username, url_key: imp.result.url_key, meta_user_id: imp.metaUserId, client_business_id: imp.clientBusinessId, photo_count: imp.result.photos.length, connected_at: new Date().toISOString() }),
        headers: { Prefer: "resolution=merge-duplicates,return=minimal" },
      });
      return back(origin, imp.result.photos.length ? "connected" : "no_photos");
    } catch (e) {
      const msg = String((e as Error)?.message || e);
      console.log("ig callback", msg.slice(0, 200));
      return back(origin, /no_instagram_account/.test(msg) ? "no_account" : /not business or creator/i.test(msg) ? "not_business" : "error");
    }
  }

  // ---- Meta: the person removed the app / asked for their data to be deleted ----
  if (req.method === "POST" && (path.endsWith("/deauthorize") || path.endsWith("/data-deletion"))) {
    const form = await req.formData().catch(() => null);
    const data = await parseSignedRequest(String(form?.get("signed_request") || ""));
    if (!data?.user_id) return json({ error: "bad signed_request" }, 400);
    const uid = String(data.user_id).replace(/[^0-9]/g, "").slice(0, 40);
    const n = uid ? await forget(`meta_user_id=eq.${uid}`) : 0;
    console.log("ig", path.endsWith("/deauthorize") ? "deauthorize" : "data-deletion", "removed", n);
    if (path.endsWith("/deauthorize")) return json({ ok: true });
    const confirmation = randomHex(8);
    return json({ url: `https://goclicktide.com/privacy?instagram_deletion=${confirmation}`, confirmation_code: confirmation });
  }

  if (req.method !== "POST") return json({ error: "Method not allowed" }, 405);
  const body = await req.json().catch(() => ({})) as { action?: string; return_to?: string };
  const action = String(body.action || "");

  if (action === "self_check") {
    const ck = req.headers.get("x-clicktide-cron-key") || "";
    if (!ck || !safeEqual(ck, await internalKey())) return json({ error: "forbidden" }, 403);
    const u = new URL(GRAPH + "/oauth/access_token");
    u.searchParams.set("client_id", APP_ID);
    u.searchParams.set("client_secret", appSecret);
    u.searchParams.set("grant_type", "client_credentials");
    const r = await fetch(u, { signal: AbortSignal.timeout(10000) });
    const d = await r.json().catch(() => ({}));
    return json({ ok: r.ok && !!d?.access_token, status: r.status, graph: GRAPH.split("/").pop(), secret_set: !!appSecret, cloudinary: !!cloudinaryCfg(), error: String(d?.error?.message || "").slice(0, 160) });
  }

  const userId = await authedUserId(req);
  if (!userId) return json({ error: "Please sign in first." }, 401);

  if (action === "start") {
    if (!appSecret) return json({ error: "Instagram isn't switched on yet." }, 503);
    if (!(await underLimit(`ig-start:user:${userId}`, 600, 10))) return json({ error: "Too many tries. Please wait a few minutes." }, 429);
    const state = randomHex(32);
    await rest("/rest/v1/oauth_states", {
      method: "POST", headers: { Prefer: "return=minimal" },
      body: JSON.stringify({ state, user_id: userId, platform: "instagram", metadata: { return_to: cleanReturn(body.return_to), server_created: true }, expires_at: new Date(Date.now() + STATE_TTL_MS).toISOString() }),
    });
    const u = new URL("https://www.facebook.com/dialog/oauth");
    u.searchParams.set("client_id", APP_ID);
    u.searchParams.set("config_id", CONFIG_ID);
    u.searchParams.set("redirect_uri", REDIRECT_URI);
    u.searchParams.set("response_type", "code");
    u.searchParams.set("state", state);
    return json({ url: u.toString() });
  }
  if (action === "status") {
    const c = await rest(`/rest/v1/instagram_connections?user_id=eq.${userId}&select=username,url_key,photo_count,connected_at&limit=1`);
    if (!Array.isArray(c) || !c[0]) return json({ connected: false });
    const s = await rest(`/rest/v1/site_scans?url_key=eq.${encodeURIComponent(c[0].url_key)}&select=result&limit=1`).catch(() => []);
    return json({ connected: true, username: c[0].username, photo_count: c[0].photo_count, connected_at: c[0].connected_at, scan: Array.isArray(s) && s[0] ? s[0].result : null });
  }
  if (action === "disconnect") {
    const n = await forget(`user_id=eq.${userId}`);
    return json({ ok: true, removed: n });
  }
  return json({ error: "Unknown action" }, 400);
});
