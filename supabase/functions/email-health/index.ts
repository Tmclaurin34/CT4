// email-health (2026-11-28): makes sure Clicktide's emails actually arrive.
// Why: support@goclicktide.com sat on Resend's suppression list for ~6 months and every
// Clicktide email to it (ops alerts, support notices) was silently dropped. Resend answers 200
// when it accepts an email and only reports a drop later, by webhook.
// Hourly via pg_cron (x-clicktide-cron-key). Each run:
//  1. Daily check email: once a day (after 13:00 UTC) it emails OPS_ALERT_EMAIL a small check
//     message, then confirms Resend reported it DELIVERED (resend-webhook -> system_email_events).
//     Not delivered within 60 minutes, or bounced / suppressed -> text the owner.
//  2. Any of Clicktide's own emails bouncing / suppressed / marked spam since the last run ->
//     text the owner right away.
//  3. Customer emails that bounced or were blocked since the last run -> a short summary email
//     (and a text if one business has 5+ in a day, which can hurt sending reputation).
// Texts go to the Clicktide owner's opted-in mobile (OPS_ALERT_SMS_USER's owner_mobile, consent
// required) through the platform A2P campaign, using the same claim log, caps and kill switch as
// owner-alerts; only 8am-9pm America/New_York (held until morning otherwise).
// ?dry_run=1 reports what it would do without sending or writing.
const supabaseUrl = Deno.env.get("SUPABASE_URL") || "https://hmihfncvahsdlmefyxyg.supabase.co";
const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") || "";
const resendKey = Deno.env.get("RESEND_API_KEY") || "";
const resendFrom = Deno.env.get("RESEND_FROM_EMAIL") || "Clicktide <support@goclicktide.com>";
const ALERT_TO = (Deno.env.get("OPS_ALERT_EMAIL") || "support@goclicktide.com").toLowerCase();
const SMS_USER = Deno.env.get("OPS_ALERT_SMS_USER") || "";
const twilioSid = Deno.env.get("TWILIO_ACCOUNT_SID") || "";
const twilioToken = Deno.env.get("TWILIO_AUTH_TOKEN") || "";
const HEARTBEAT_URL = Deno.env.get("EMAIL_HEALTH_HEARTBEAT_URL") || "";
const FAIL_TYPES = ["email.bounced", "email.suppressed", "email.complained"];
const CANARY_SUBJECT = "Clicktide daily email check";

const json = (b: unknown, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { "Content-Type": "application/json" } });
function fetchT(url: string, init: RequestInit = {}, ms = 15000) {
  const c = new AbortController();
  const t = setTimeout(() => c.abort(), ms);
  return fetch(url, { ...init, signal: c.signal }).finally(() => clearTimeout(t));
}
async function rest(path: string, init: RequestInit = {}) {
  const r = await fetchT(`${supabaseUrl}${path}`, {
    ...init,
    headers: { apikey: serviceRoleKey, Authorization: `Bearer ${serviceRoleKey}`, "Content-Type": "application/json", ...(init.headers || {}) },
  });
  const t = await r.text();
  const d = t ? JSON.parse(t) : null;
  if (!r.ok) throw new Error(d?.message || d?.error || r.statusText);
  return d;
}
// Same US-number rule as owner-alerts.
function usPhone(value?: string | null) {
  const digits = String(value || "").replace(/\D/g, "");
  const ten = digits.length === 11 && digits.startsWith("1") ? digits.slice(1) : digits;
  return /^[2-9]\d{2}[2-9]\d{6}$/.test(ten) ? `+1${ten}` : "";
}
async function sha256Hex(s: string) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, "0")).join("");
}
function nyHour(d = new Date()) {
  return Number(new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", hour: "numeric", hour12: false }).format(d)) % 24;
}
const plain = (v: string, max: number) => String(v || "").replace(/[^\x20-\x7E]/g, "").replace(/\s+/g, " ").trim().slice(0, max);

// Text the Clicktide owner. Returns what happened (never throws).
async function textOwner(body: string, dedupe: string, dryRun: boolean): Promise<string> {
  try {
    if (!SMS_USER || !twilioSid || !twilioToken) return "sms_not_configured";
    const rows = await rest(`/rest/v1/clicktide?user_id=eq.${SMS_USER}&select=owner_mobile,owner_sms_consent&order=id.asc&limit=1`);
    const r = Array.isArray(rows) ? rows[0] : null;
    const to = usPhone(r?.owner_mobile);
    if (!r?.owner_sms_consent || !to) return "owner_not_opted_in";
    const reg = await rest("/rest/v1/a2p_registrations?reg_type=eq.platform&sms_status=eq.active&messaging_service_sid=not.is.null&select=messaging_service_sid&limit=1");
    const msid = Array.isArray(reg) && reg[0]?.messaging_service_sid ? String(reg[0].messaging_service_sid) : "";
    if (!msid) return "sms_kill_switch_off";
    const text = plain(body, 120) + " Reply STOP to opt out.";
    if (dryRun) return "would_text: " + text;
    const claim = await rest("/rest/v1/rpc/clicktide_owner_sms_claim", {
      method: "POST",
      body: JSON.stringify({ p_user_id: SMS_USER, p_kind: "ops_email_health", p_dedupe_key: dedupe, p_to_hash: await sha256Hex(to), p_to_last4: to.slice(-4), p_body: text, p_user_daily_cap: 6, p_dest_daily_cap: 8, p_kind_daily_cap: 12 }),
    });
    if (!claim?.claimed) return "not_sent: " + String(claim?.reason || "claim refused");
    const resp = await fetchT(`https://api.twilio.com/2010-04-01/Accounts/${twilioSid}/Messages.json`, {
      method: "POST",
      headers: { Authorization: "Basic " + btoa(`${twilioSid}:${twilioToken}`), "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({ To: to, MessagingServiceSid: msid, Body: text }),
    });
    const d = await resp.json().catch(() => ({}));
    await rest(`/rest/v1/owner_sms_log?id=eq.${claim.id}`, {
      method: "PATCH",
      headers: { Prefer: "return=minimal" },
      body: JSON.stringify(resp.ok ? { status: "accepted", provider_message_id: String(d?.sid || "") } : { status: "failed", error: String(d?.message || resp.status) }),
    }).catch(() => {});
    return resp.ok ? "texted" : "twilio_error: " + String(d?.message || resp.status);
  } catch (e) {
    return "sms_error: " + (e instanceof Error ? e.message : String(e));
  }
}

async function sendEmail(subject: string, html: string, tags: Array<{ name: string; value: string }>) {
  const r = await fetchT("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: `Bearer ${resendKey}`, "Content-Type": "application/json" },
    body: JSON.stringify({ from: resendFrom, to: [ALERT_TO], subject, html, tags }),
  });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d?.message || `Resend ${r.status}`);
  return String(d?.id || "");
}

Deno.serve(async (req) => {
  let expected = "";
  try { expected = String(await rest("/rest/v1/rpc/clicktide_internal_key", { method: "POST", body: "{}" }) || ""); } catch { /* */ }
  if (!expected || (req.headers.get("x-clicktide-cron-key") || "") !== expected) return json({ error: "Unauthorized" }, 401);
  const dryRun = new URL(req.url).searchParams.get("dry_run") === "1";
  const forceCanary = new URL(req.url).searchParams.get("check_now") === "1";
  // One-time setup check: send a single "texts work" message to the owner.
  if (new URL(req.url).searchParams.get("test_sms") === "1") {
    return json({ ok: true, sms: await textOwner("Clicktide: email health alerts are set up. You will get a text here if our emails stop arriving.", `email-health:test:${new Date().toISOString().slice(0, 13)}`, dryRun) });
  }
  const now = new Date();
  const out: Record<string, unknown> = { ok: true, dry_run: dryRun };
  const alerts: string[] = [];
  try {
    const st = (await rest("/rest/v1/email_health_state?id=eq.1&select=*"))?.[0] || {};
    const since = st.last_run_at || new Date(Date.now() - 3600000).toISOString();
    const patch: Record<string, unknown> = { last_run_at: now.toISOString(), updated_at: now.toISOString() };

    // 1. our own emails failing since the last run
    const fails = await rest(`/rest/v1/system_email_events?event_type=in.(${FAIL_TYPES.join(",")})&occurred_at=gt.${encodeURIComponent(since)}&select=provider_message_id,event_type,to_addresses,subject&order=occurred_at.asc&limit=50`) as Array<Record<string, any>>;
    // Shopify-store accounts get a placeholder login email (@shopify-users.goclicktide.com) that has
    // no mailbox on purpose, so Supabase's security notices to them always bounce. Not a real problem.
    const placeholder = (f: Record<string, any>) => (f.to_addresses || []).length > 0 &&
      (f.to_addresses || []).every((a: string) => /@shopify-users\.goclicktide\.com$/i.test(String(a || "").trim()));
    const ownFails = fails.filter((f) => f.provider_message_id !== st.canary_id && !placeholder(f));
    out.own_email_failures = ownFails.length;
    out.placeholder_bounces_ignored = fails.filter(placeholder).length;
    if (ownFails.length) {
      const f = ownFails[0];
      const what = f.event_type === "email.suppressed" ? "blocked by Resend" : f.event_type === "email.complained" ? "marked as spam" : "bounced";
      alerts.push(`Clicktide alert: ${ownFails.length} of our own emails ${what}. Check Resend suppressions. E.g. to ${(f.to_addresses || [])[0] || "?"}`);
    }

    // 2. the daily check email
    if (st.canary_id && !st.canary_alerted && st.canary_result !== "delivered") {
      const ev = await rest(`/rest/v1/system_email_events?provider_message_id=eq.${encodeURIComponent(st.canary_id)}&select=event_type`) as Array<{ event_type: string }>;
      const types = ev.map((e) => e.event_type);
      const failed = types.find((t) => FAIL_TYPES.includes(t));
      const ageMin = (Date.now() - Date.parse(st.canary_sent_at)) / 60000;
      if (types.includes("email.delivered")) patch.canary_result = "delivered";
      else if (failed) { patch.canary_result = "failed: " + failed; patch.canary_alerted = true; alerts.push(`Clicktide alert: today's email check to ${ALERT_TO} was ${failed === "email.suppressed" ? "blocked by Resend" : "not delivered (" + failed.replace("email.", "") + ")"}. Alerts may not reach you.`); }
      else if (ageMin > 60) { patch.canary_result = "failed: not delivered after 60 min"; patch.canary_alerted = true; alerts.push(`Clicktide alert: today's email check to ${ALERT_TO} was not delivered after an hour. Alerts may not reach you.`); }
      else patch.canary_result = "pending";
    }
    const lastCanary = st.canary_sent_at ? Date.parse(st.canary_sent_at) : 0;
    if (forceCanary || (Date.now() - lastCanary > 23 * 3600000 && now.getUTCHours() >= 13)) {
      if (dryRun) out.would_send_check = true;
      else if (resendKey) {
        const id = await sendEmail(CANARY_SUBJECT,
          `<div style="font-family:Arial,sans-serif;font-size:14px;color:#111827">This is Clicktide's automatic daily check that our emails reach <b>${ALERT_TO}</b>. Nothing to do. If you stop getting this every day, Clicktide will text you.</div>`,
          [{ name: "ct_kind", value: "email_check" }]);
        Object.assign(patch, { canary_id: id, canary_sent_at: now.toISOString(), canary_result: "pending", canary_alerted: false });
        out.check_email_sent = id;
      }
    }

    // 3. customer emails that failed since the last run
    const cf = await rest(`/rest/v1/message_events?event_type=in.(email.bounced,email.suppressed)&occurred_at=gt.${encodeURIComponent(since)}&select=user_id&limit=1000`) as Array<{ user_id: string }>;
    out.customer_email_failures = cf.length;
    if (cf.length) {
      const per = new Map<string, number>();
      for (const r of cf) per.set(r.user_id, (per.get(r.user_id) || 0) + 1);
      const day = await rest(`/rest/v1/message_events?event_type=in.(email.bounced,email.suppressed)&occurred_at=gt.${encodeURIComponent(new Date(Date.now() - 86400000).toISOString())}&select=user_id&limit=5000`) as Array<{ user_id: string }>;
      const perDay = new Map<string, number>();
      for (const r of day) perDay.set(r.user_id, (perDay.get(r.user_id) || 0) + 1);
      const heavy = [...perDay.entries()].filter(([u, n]) => n >= 5 && per.has(u));
      if (heavy.length) alerts.push(`Clicktide alert: ${heavy.length} business(es) had 5+ customer emails bounce or get blocked today. Check the back office.`);
      if (!dryRun && resendKey) {
        const ids = [...per.keys()];
        const biz = await rest(`/rest/v1/clicktide?user_id=in.(${ids.join(",")})&select=user_id,business_name`).catch(() => []) as Array<{ user_id: string; business_name: string }>;
        const name = new Map(biz.map((b) => [b.user_id, b.business_name]));
        const rows = ids.map((u) => `<li>${String(name.get(u) || u).replace(/[<>&]/g, "")}: ${per.get(u)} customer email(s) bounced or blocked</li>`).join("");
        await sendEmail(`Clicktide: ${cf.length} customer email(s) didn't arrive`,
          `<div style="font-family:Arial,sans-serif;font-size:14px;color:#111827"><p>These customer emails were accepted but not delivered (bounced, or the address is blocked after earlier bounces). Those customers are now marked "can't reach" by email.</p><ul>${rows}</ul></div>`,
          [{ name: "ct_kind", value: "email_health" }]).catch((e) => { out.summary_email_error = String(e); });
      }
    }

    // 4. texts (daytime only; held otherwise)
    let pending = String(st.pending_sms || "");
    if (alerts.length) pending = alerts.join(" ");
    const hour = nyHour(now);
    if (pending && hour >= 8 && hour < 21) {
      out.sms = await textOwner(pending, `email-health:${now.toISOString().slice(0, 13)}`, dryRun);
      if (!dryRun && String(out.sms).startsWith("texted")) pending = "";
    } else if (pending) out.sms = "held_for_daytime";
    patch.pending_sms = pending || null;
    out.alerts = alerts;

    if (!dryRun) {
      await rest("/rest/v1/email_health_state?id=eq.1", { method: "PATCH", headers: { Prefer: "return=minimal" }, body: JSON.stringify(patch) });
      if (HEARTBEAT_URL) await fetchT(HEARTBEAT_URL, {}, 5000).catch(() => {});
    } else out.would_patch = patch;
    return json(out);
  } catch (e) {
    return json({ ok: false, error: e instanceof Error ? e.message : String(e) }, 500);
  }
});
