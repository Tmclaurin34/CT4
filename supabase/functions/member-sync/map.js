// Pure mapping for member-sync (plain JS so it can be tested outside Deno).
// Stripe subscription (expanded customer) -> member_subscriptions row. No invoices or payment links:
// a failed card is between the business and its member, so Clicktide doesn't read or store it.

const DAYS = { day: 1, week: 7, month: 30.4375, year: 365.25 };
const ts = (n) => (Number(n) > 0 ? new Date(Number(n) * 1000).toISOString() : null);
const obj = (v) => (v && typeof v === "object" ? v : {});

export function digits10(p) {
  const d = String(p || "").replace(/\D/g, "");
  return d.length >= 10 ? d.slice(-10) : "";
}

// Monthly value of one subscription: every recurring item, normalised to a 30.4-day month.
export function monthlyAmount(sub) {
  let cents = 0;
  for (const it of (obj(sub.items).data || [])) {
    const price = obj(it.price || it.plan);
    const rec = obj(price.recurring);
    const interval = rec.interval || price.interval || "month";
    const count = Number(rec.interval_count || price.interval_count || 1) || 1;
    const unit = Number(price.unit_amount ?? price.amount ?? 0) || 0;
    const qty = Number(it.quantity ?? 1) || 1;
    const days = (DAYS[interval] || DAYS.month) * count;
    cents += unit * qty * (DAYS.month / days);
  }
  return Math.round(cents) / 100;
}

// Newer Stripe API versions moved current_period_end onto the items.
function periodEnd(sub) {
  if (sub.current_period_end) return ts(sub.current_period_end);
  const ends = (obj(sub.items).data || []).map((i) => Number(i.current_period_end) || 0).filter(Boolean);
  return ends.length ? ts(Math.max(...ends)) : null;
}

export function mapSub(sub, userId, customerId) {
  const cus = obj(sub.customer);
  return {
    user_id: userId,
    platform: "stripe",
    subscription_id: String(sub.id),
    customer_id: customerId || null,
    platform_customer_id: String(cus.id || (typeof sub.customer === "string" ? sub.customer : "")) || null,
    status: String(sub.status || "unknown"),
    monthly_amount: monthlyAmount(sub),
    currency: sub.currency ? String(sub.currency) : null,
    cancel_at_period_end: !!sub.cancel_at_period_end || (!!sub.cancel_at && sub.status !== "canceled"),
    started_at: ts(sub.start_date || sub.created),
    canceled_at: ts(sub.canceled_at),
    ended_at: ts(sub.ended_at),
    current_period_end: periodEnd(sub),
    payment_failed_at: null,
    pay_url: null,
    updated_at: new Date().toISOString(),
  };
}

// Match a Stripe customer to a Clicktide customer of the same business: email first, then phone.
export function matcher(customers) {
  const byEmail = new Map(), byPhone = new Map();
  for (const c of customers) {
    const e = String(c.email || "").trim().toLowerCase();
    if (e && !byEmail.has(e)) byEmail.set(e, c.id);
    const p = digits10(c.phone);
    if (p && !byPhone.has(p)) byPhone.set(p, c.id);
  }
  return (stripeCustomer) => {
    const sc = obj(stripeCustomer);
    const e = String(sc.email || "").trim().toLowerCase();
    if (e && byEmail.has(e)) return byEmail.get(e);
    const p = digits10(sc.phone);
    if (p && byPhone.has(p)) return byPhone.get(p);
    return null;
  };
}
