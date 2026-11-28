// Two-step verification before big wallet spending (2026-11-28, owner-approved).
// Used by printify/gelato/customcat-fulfill-gift for MANUAL sends only, before anything is
// claimed or charged. The rule itself lives in SQL (clicktide_gift_spend_gate): more than $50 of
// manual gift sends in 24 hours needs a session that passed two-step verification (aal2).

// The caller's session level ("aal1"/"aal2"). Only call this AFTER the same bearer token was
// verified with Supabase Auth (authedUserId), so the claims can be trusted.
export function sessionAal(req: Request): string {
  const token = (req.headers.get("authorization") || "").replace(/^bearer\s+/i, "");
  const part = token.split(".")[1] || "";
  if (!part) return "";
  try {
    const b64 = part.replace(/-/g, "+").replace(/_/g, "/").padEnd(Math.ceil(part.length / 4) * 4, "=");
    return String(JSON.parse(atob(b64))?.aal || "");
  } catch {
    return "";
  }
}

export type GateResult = { ok: true } | { ok: false; status: number; code: string; message: string };

const NOTHING_CHARGED = "Nothing was charged.";

// Fails closed: a gift send spends money.
export async function giftSpendGate(
  supabaseUrl: string,
  serviceRoleKey: string,
  userId: string,
  amount: number,
  aal: string,
): Promise<GateResult> {
  let out: { ok?: boolean; code?: string; limit?: number } | null = null;
  try {
    const r = await fetch(`${supabaseUrl}/rest/v1/rpc/clicktide_gift_spend_gate`, {
      method: "POST",
      headers: { apikey: serviceRoleKey, Authorization: `Bearer ${serviceRoleKey}`, "Content-Type": "application/json" },
      body: JSON.stringify({ p_user: userId, p_amount: amount, p_aal: aal }),
    });
    if (r.ok) out = await r.json();
    else console.error("gift spend gate:", r.status, (await r.text()).slice(0, 200));
  } catch (e) {
    console.error("gift spend gate:", e instanceof Error ? e.message : e);
  }
  if (!out) {
    return { ok: false, status: 503, code: "gate_unavailable", message: `We couldn't check your account security just now. ${NOTHING_CHARGED} Please try again in a minute.` };
  }
  if (out.ok === true) return { ok: true };
  const limit = Number(out.limit || 50);
  if (out.code === "mfa_required") {
    return {
      ok: false, status: 403, code: "mfa_required",
      message: `For your security, sending more than $${limit} of gifts in a day needs your two-step code. Confirm your code, then send again. ${NOTHING_CHARGED}`,
    };
  }
  return {
    ok: false, status: 403, code: "mfa_setup_required",
    message: `For your security, sending more than $${limit} of gifts in a day needs two-step verification. Turn it on in Settings → Security, then send again. ${NOTHING_CHARGED}`,
  };
}
