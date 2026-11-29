type J = Record<string, unknown>;
type Conn = any; type Addr = any; type Who = any; type Order = any;
const SQUARE_VERSION = "2024-01-18";
const MAX_PAGES = 10; // free-audit default pull
const FETCH_TIMEOUT_MS = 12_000;
type FetchStats = { raw: number; anonymous: number; truncated: boolean; window_days?: number };
type FetchOpts = { maxPages: number; deadline: number; stats: FetchStats; onPage?: (n: number) => void };
const defaultOpts = (): FetchOpts => ({ maxPages: MAX_PAGES, deadline: Infinity, stats: { raw: 0, anonymous: 0, truncated: false } });
function pageGuard(o: FetchOpts, page: number) {
  if (Date.now() > o.deadline) { o.stats.truncated = true; return false; }
  return page < o.maxPages;
}
function lastPage(o: FetchOpts, page: number, more: boolean) {
  if (more && page === o.maxPages - 1) o.stats.truncated = true;
}
const obj = (v: unknown): J => (v && typeof v === "object" && !Array.isArray(v) ? v as J : {});
const arr = (v: unknown): unknown[] => (Array.isArray(v) ? v : []);
const str = (v: unknown) => (v == null ? "" : String(v));
const iso = (ms: number) => new Date(ms).toISOString();
class ProviderError extends Error {
  status: number;
  platform: string;
  constructor(platform: string, what: string, status: number) {
    super(`${platform} ${what} ${status}`);
    this.status = status;
    this.platform = platform;
  }
}
async function fetchT(url: string, init: RequestInit = {}, ms = FETCH_TIMEOUT_MS): Promise<Response> {
  const ac = new AbortController();
  const timer = setTimeout(() => ac.abort(), ms);
  try {
    return await fetch(url, { ...init, signal: ac.signal });
  } finally {
    clearTimeout(timer);
  }
}
function cleanAddr(line1?: string, line2?: string, city?: string, state?: string, zip?: string, country?: string): Addr | undefined {
  const c = String(country || "").trim().toUpperCase();
  if (c && !["US", "USA", "UNITED STATES"].includes(c)) return undefined;
  const address = [String(line1 || "").trim(), String(line2 || "").trim()].filter(Boolean).join(", ").slice(0, 120);
  const cityV = String(city || "").trim().slice(0, 60);
  const stateV = String(state || "").trim().slice(0, 20);
  const zipV = String(zip || "").trim().slice(0, 12);
  if (!address || !cityV || !stateV || !/^[0-9]{5}(-[0-9]{4})?$/.test(zipV)) return undefined;
  return { address, city: cityV, state: stateV, zip: zipV };
}
function squareCustomer(cu: J): Who {
  const a = obj(cu.address);
  return {
    email: str(cu.email_address), phone: str(cu.phone_number),
    name: [str(cu.given_name), str(cu.family_name)].filter(Boolean).join(" "),
    addr: cleanAddr(str(a.address_line_1), str(a.address_line_2), str(a.locality), str(a.administrative_district_level_1), str(a.postal_code), str(a.country)),
    emailOptOut: obj(cu.preferences).email_unsubscribed === true,
  };
}
function squareHeaders(token: string) {
  return { Authorization: `Bearer ${token}`, "Square-Version": SQUARE_VERSION, "Content-Type": "application/json" };
}
async function squareOrders(c: Conn, since: string, o: FetchOpts = defaultOpts()): Promise<Order[]> {
  const h = squareHeaders(c.access_token);
  const locRes = await fetchT("https://connect.squareup.com/v2/locations", { headers: h });
  if (!locRes.ok) throw new ProviderError("square", "locations", locRes.status);
  const locIds = arr(obj(await locRes.json()).locations).map((l) => str(obj(l).id)).filter(Boolean).slice(0, 10);
  if (!locIds.length) return [];
  const raw: J[] = [];
  let cursor = "";
  for (let page = 0; pageGuard(o, page); page++) {
    const body: J = {
      location_ids: locIds, limit: 100,
      query: { filter: { date_time_filter: { closed_at: { start_at: since } }, state_filter: { states: ["COMPLETED"] } }, sort: { sort_field: "CLOSED_AT" } },
    };
    if (cursor) body.cursor = cursor;
    const oRes = await fetchT("https://connect.squareup.com/v2/orders/search", { method: "POST", headers: h, body: JSON.stringify(body) });
    if (!oRes.ok) throw new ProviderError("square", "orders", oRes.status);
    const data = obj(await oRes.json());
    raw.push(...arr(data.orders).map(obj));
    o.onPage?.(raw.length);
    cursor = str(data.cursor);
    lastPage(o, page, !!cursor);
    if (!cursor) break;
  }
  const out: Order[] = [];
  const cache = new Map<string, Who | null>();
  o.stats.raw += raw.length;
  for (const ord of raw) {
    if (Date.now() > o.deadline) { o.stats.truncated = true; break; }
    const cid = str(ord.customer_id);
    let who: Who | null = null;
    if (cid) {
      if (!cache.has(cid)) {
        try {
          const cr = await fetchT(`https://connect.squareup.com/v2/customers/${encodeURIComponent(cid)}`, { headers: h });
          cache.set(cid, cr.ok ? squareCustomer(obj(obj(await cr.json()).customer)) : null);
        } catch { cache.set(cid, null); }
      }
      who = cache.get(cid) || null;
    }
    if (!who || (!who.email && !who.phone)) { o.stats.anonymous++; continue; }
    out.push({ id: str(ord.id), ...who, amount: (Number(obj(ord.total_money).amount) || 0) / 100, at: str(ord.closed_at) || str(ord.created_at) });
  }
  return out;
}
export { squareOrders, defaultOpts };
