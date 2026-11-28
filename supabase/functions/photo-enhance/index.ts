// photo-enhance (PREVIEW, Mailer Studio, 2026-11-28)
// POST { url_key, photo: <index> | "logo" } -> a print-ready copy made by Cloudinary.
// Only photos that site-brand-scan found on the business's own website can be sent (looked up server-side
// from site_scans), so this can't be used to store arbitrary images in our Cloudinary account.
// The transformed copy is made eagerly at upload, so Cloudinary "Strict transformations" can stay ON.
//   photo: AI cleanup of compression blur + AI upscaling + auto light/colour, delivered as a high-quality JPEG.
//   logo:  redrawn as clean vector art (SVG) so edges stay sharp at any print size.
// The owner always sees before/after and chooses; nothing is mailed from here.
// Needs CLOUDINARY_URL (cloudinary://API_KEY:API_SECRET@CLOUD_NAME) or CLOUDINARY_API_KEY + CLOUDINARY_API_SECRET + CLOUDINARY_CLOUD_NAME. Without them: 501 not_configured.
// Rate limits: signed-in owners 40/day, anonymous 10/hour per IP hash, 400/day overall (Cloudinary credits).
const supabaseUrl = Deno.env.get("SUPABASE_URL") || "https://hmihfncvahsdlmefyxyg.supabase.co";
const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") || "";
const cloudinaryUrl = Deno.env.get("CLOUDINARY_URL") || "";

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
  if (!r.ok) throw new Error(`db ${r.status}`);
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
async function hex(algo: "SHA-1" | "SHA-256", s: string) {
  const b = await crypto.subtle.digest(algo, new TextEncoder().encode(s));
  return Array.from(new Uint8Array(b)).map((x) => x.toString(16).padStart(2, "0")).join("");
}
function clientIp(req: Request) {
  const cf = req.headers.get("cf-connecting-ip");
  if (cf) return cf.trim();
  const real = req.headers.get("x-real-ip");
  if (real) return real.trim();
  return (req.headers.get("x-forwarded-for") || "").split(",")[0].trim() || "unknown";
}
async function ipActor(ip: string) {
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode("site-scan-ip|" + serviceRoleKey), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = new Uint8Array(await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(ip)));
  return "ip:" + Array.from(sig.slice(0, 16)).map((x) => x.toString(16).padStart(2, "0")).join("");
}
function safeEqual(a: string, b: string) {
  if (!a || !b || a.length !== b.length) return false;
  let m = 0;
  for (let i = 0; i < a.length; i++) m |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return m === 0;
}
function parseCloudinary() {
  // accepts "cloudinary://KEY:SECRET@CLOUD" with or without a leading "CLOUDINARY_URL=" and surrounding spaces/quotes
  const v = cloudinaryUrl.trim().replace(/^CLOUDINARY_URL\s*=\s*/i, "").replace(/^["']|["']$/g, "").trim();
  const m = v.match(/^cloudinary:\/\/([^:]+):([^@]+)@([^/?#\s]+)/);
  if (m && !/[<>]/.test(m[0])) return { key: m[1], secret: m[2], cloud: m[3] };
  // or three separate secrets (Cloudinary's console shows the URL only as a template)
  const key = (Deno.env.get("CLOUDINARY_API_KEY") || "").trim();
  const secret = (Deno.env.get("CLOUDINARY_API_SECRET") || "").trim();
  const cloud = (Deno.env.get("CLOUDINARY_CLOUD_NAME") || "").trim();
  return key && secret && /^[a-z0-9_-]+$/i.test(cloud) ? { key, secret, cloud } : null;
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return json({ error: "Method not allowed" }, 405);
  const cfg = parseCloudinary();
  if (!cfg) return json({ ok: false, code: "not_configured", error: "Photo sharpening isn't switched on yet." }, 501);
  try {
    const body = await req.json().catch(() => ({})) as { url_key?: string; photo?: number | string };
    const mode = body.photo === "logo" ? "logo" : "photo";
    const urlKey = String(body.url_key || "").slice(0, 300);
    if (!urlKey) return json({ ok: false, code: "bad_request", error: "Scan the website first." }, 400);
    const scanRows = await rest(`/rest/v1/site_scans?url_key=eq.${encodeURIComponent(urlKey)}&select=result&limit=1`);
    const scanned = Array.isArray(scanRows) && scanRows[0] ? scanRows[0].result : null;
    const picked = mode === "logo" ? scanned?.logo : (Array.isArray(scanned?.photos) ? scanned.photos[Number(body.photo)] : null);
    if (!picked?.url) return json({ ok: false, code: "not_found", error: "That photo isn't from your website scan." }, 400);
    if (mode === "photo" && (picked.stock || picked.faces_closeup)) return json({ ok: false, code: "not_allowed", error: "Stock photos and close-up faces can't be used." }, 400);
    let src: URL;
    try { src = new URL(String(picked.url)); } catch { return json({ ok: false, code: "bad_url", error: "That photo address isn't valid." }, 400); }

    const cronKey = req.headers.get("x-clicktide-cron-key") || "";
    const isInternal = !!cronKey && safeEqual(cronKey, await internalKey());
    const userId = isInternal ? "" : await authedUserId(req);
    const actor = isInternal ? "internal" : userId ? `user:${userId}` : await ipActor(clientIp(req));
    if (!isInternal) {
      const since = new Date(Date.now() - (userId ? 864e5 : 3600e3)).toISOString();
      const mine = await rest(`/rest/v1/site_scan_log?kind=eq.enhance&actor=eq.${encodeURIComponent(actor)}&created_at=gt.${encodeURIComponent(since)}&select=id&limit=41`);
      if ((mine || []).length >= (userId ? 40 : 10)) return json({ ok: false, code: "rate_limited", error: "You've reached the limit for photo sharpening. Please try again later." }, 429);
      const day = await rest(`/rest/v1/site_scan_log?kind=eq.enhance&created_at=gt.${encodeURIComponent(new Date(Date.now() - 864e5).toISOString())}&select=id&limit=401`);
      if ((day || []).length >= 400) return json({ ok: false, code: "busy", error: "Photo sharpening is busy right now. Please try again tomorrow." }, 429);
    }
    await rest("/rest/v1/site_scan_log", { method: "POST", body: JSON.stringify({ actor, url_key: `enhance:${mode}:${src.hostname}`.slice(0, 200), cached: false, kind: "enhance" }), headers: { Prefer: "return=minimal" } });

    // 1) Cloudinary copies the photo from the website (signed upload by URL). Same photo -> same id, so repeats are cheap.
    const publicId = (await hex("SHA-256", src.toString() + "|" + mode)).slice(0, 24);
    // Transformation chosen up front and made eagerly, so no unsigned on-the-fly transformations are needed.
    const mp = (Number(picked.w) || 0) * (Number(picked.h) || 0) / 1e6;
    const transform = mode === "logo" ? "e_vectorize:colors:8:detail:0.9/f_svg"
      // AI upscale is 4x and the plan caps output at 25 MP: cap the input at 1250 px first, then
      // trim the result to a print-friendly 3000 px. Photos already big enough just get cleanup + light.
      : (mp > 0 && mp < 4
        ? ["c_limit,h_1250,w_1250", "e_gen_restore", "e_upscale", "c_limit,h_3000,w_3000", "e_enhance", "q_auto:best", "f_jpg"]
        : ["e_enhance", "q_auto:best", "f_jpg"]).join("/");
    const ts = Math.floor(Date.now() / 1000);
    const params: Record<string, string> = { eager: transform, folder: "mailer-preview", overwrite: "false", public_id: publicId, timestamp: String(ts) };
    const toSign = Object.keys(params).sort().map((k) => `${k}=${params[k]}`).join("&") + cfg.secret;
    const form = new FormData();
    form.set("file", src.toString());
    // eager runs synchronously so the print-ready copy exists before we answer
    for (const [k, v] of Object.entries(params)) form.set(k, v);
    form.set("api_key", cfg.key);
    form.set("signature", await hex("SHA-1", toSign));
    const up = await fetch(`https://api.cloudinary.com/v1_1/${encodeURIComponent(cfg.cloud)}/image/upload`, { method: "POST", body: form, signal: AbortSignal.timeout(45000) });
    const u = await up.json().catch(() => ({}));
    if (!up.ok || !u?.public_id) {
      console.log("cloudinary upload", up.status, String(u?.error?.message || "").slice(0, 200));
      return json({ ok: false, code: "upload_failed", error: "We couldn't copy that photo from the website." }, 502);
    }
    // 2) The print-ready version was made eagerly at upload (works with Strict transformations on).
    const out = String(u?.eager?.[0]?.secure_url || u?.eager?.[0]?.url || "").replace(/^http:\/\//, "https://");
    // make sure the print-ready copy really exists (generative steps can fail after upload)
    let ready = false;
    if (out) {
      // AI steps (restore/upscale) finish in the background: Cloudinary answers 423 until then. Wait up to ~70 s.
      const until = Date.now() + 70000;
      for (let attempt = 0; Date.now() < until && !ready; attempt++) {
        try {
          const chk = await fetch(out, { signal: AbortSignal.timeout(45000) });
          ready = chk.ok && (chk.headers.get("content-type") || "").startsWith("image/");
          // while the AI copy is still being made Cloudinary answers 423, or 401/404 when Strict transformations is on
          const pending = [401, 404, 420, 423].includes(chk.status);
          if (!ready && !pending) { console.log("enhanced copy failed", chk.status, String(chk.headers.get("x-cld-error") || "").slice(0, 160)); await chk.body?.cancel(); break; }
          await chk.body?.cancel();
        } catch { /* retry */ }
        if (!ready) await new Promise((r) => setTimeout(r, 5000));
      }
    }
    if (!out || !ready) {
      console.log("cloudinary eager missing", String(JSON.stringify(u?.eager || "")).slice(0, 200));
      return json({ ok: false, code: "enhance_failed", error: "Photo sharpening didn't work for that photo." }, 502);
    }
    return json({ ok: true, mode, original: { url: src.toString(), w: u.width, h: u.height }, enhanced_url: out, upscaled: mode === "photo" && /e_upscale/.test(transform) });
  } catch (e) {
    console.log("enhance error", String((e as Error)?.message || e).slice(0, 200));
    return json({ ok: false, code: "enhance_failed", error: "Photo sharpening didn't work for that photo." }, 502);
  }
});
