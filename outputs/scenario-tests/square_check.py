#!/usr/bin/env python3
"""Square sandbox end-to-end: what Clicktide's reader returned per case, then the same orders applied
through the real clicktide_pos_apply_orders in ONE throw-away transaction (rolled back).
Usage: square_check.py <seed.json> <reader_out.json> <q.sh>"""
import json, subprocess, sys

seed = json.load(open(sys.argv[1]))
out = json.load(open(sys.argv[2]))
Q = sys.argv[3]
by_id = {o["id"]: o for o in out["orders"]}

print("READER (what Clicktide pulled from Square):")
seen = set()
for c in seed["cases"]:
    got = [by_id[o] for o in c.get("orders", []) if o in by_id]
    seen.update(o for o in c.get("orders", []))
    amt = sum(g["amount"] for g in got)
    who = ", ".join(sorted({(g.get("email") or g.get("phone") or "?") for g in got})) or "-"
    print(f"  {c['key']:26s} {len(got)}/{len(c.get('orders', []))} orders tied to a customer, ${amt:g}  [{who}]  expect: {c['expect']}")
extra = [o for o in out["orders"] if o["id"] not in seen]
print(f"  orders not from this seed: {len(extra)}; reader stats: {out['stats']}")

# Apply all mapped orders through the real database function, then read back per customer.
orders = [{"id": o["id"], "email": (o.get("email") or None), "phone": (o.get("phone") or None), "name": o.get("name") or None,
           "amount": o["amount"], "at": o["at"],
           "address": (o.get("addr") or {}).get("address"), "city": (o.get("addr") or {}).get("city"),
           "state": (o.get("addr") or {}).get("state"), "zip": (o.get("addr") or {}).get("zip"),
           "email_opt_out": bool(o.get("emailOptOut")), "void": bool(o.get("void"))} for o in out["orders"]]
checks = [{"key": c["key"], "email": c.get("email"), "phone": c.get("phone"), "visits": c.get("visits"), "spent": c.get("spent"), "address": c.get("address", False)}
          for c in seed["cases"] if c.get("email") or c.get("phone")]
sql = """do $$
declare A uuid := '675f5e6d-2de0-43e3-91f9-8126b5e6967a'; conn uuid := gen_random_uuid(); j jsonb; j2 jsonb; res jsonb := '[]'::jsonb; c jsonb; r record;
begin
  insert into platform_connections(id,user_id,platform,merchant_id,access_token,is_active,connected_at) values (conn,A,'square','sandbox-test','x',true,now());
  j := clicktide_pos_apply_orders(conn, $o$ORDERS$o$::jsonb);
  j2 := clicktide_pos_apply_orders(conn, $o$ORDERS$o$::jsonb);
  for c in select * from jsonb_array_elements($c$CHECKS$c$::jsonb) loop
    select count(*) n, coalesce(sum(visits),0) v, coalesce(sum(total_spent),0) s, bool_or(coalesce(address,'')<>'') a into r
      from customers where user_id = A and ((c->>'email' is not null and clicktide_email_norm(email) = c->>'email')
                                          or (c->>'phone' is not null and phone like '%'||(c->>'phone')));
    res := res || jsonb_build_object('key',c->>'key','customers',r.n,'visits',r.v,'spent',r.s,'address',r.a,'want_visits',c->'visits','want_spent',c->'spent','want_address',c->'address');
  end loop;
  raise exception 'RESULT %', jsonb_build_object('first_run', j, 'second_run', j2, 'rows', res);
end $$;""".replace("ORDERS", json.dumps(orders)).replace("CHECKS", json.dumps(checks))
raw = subprocess.run([Q, sql], capture_output=True, text=True).stdout
msg = json.loads(raw).get("message", raw)
import re
m = re.search(r"RESULT (\{.*\})", msg, re.S)
if not m:
    raise SystemExit(msg[:1500])
R = json.loads(m.group(1))
f, s2 = R["first_run"], R["second_run"]
print(f"\nDATABASE (real clicktide_pos_apply_orders, rolled back):")
print(f"  first run:  applied {f.get('applied')}, created {f.get('created')}, updated {f.get('updated')}, duplicates {f.get('duplicates')}, addresses {f.get('addresses')}")
print(f"  second run (same orders again): applied {s2.get('applied')}, duplicates {s2.get('duplicates')}")
for r in R["rows"]:
    ok = r["customers"] == (1 if r["want_visits"] else r["customers"]) and r["visits"] == r["want_visits"] and abs(float(r["spent"]) - float(r["want_spent"] or 0)) < .01 and (not r["want_address"] or r["address"])
    print(f"  {'PASS' if ok else 'FAIL'} {r['key']:26s} customers={r['customers']} visits={r['visits']} (want {r['want_visits']}) spent=${float(r['spent']):g} (want ${r['want_spent']})" + (f" address={r['address']}" if r["want_address"] else ""))
