#!/usr/bin/env python3
"""Fill the Square SANDBOX test store with fake customers and sales (2026-11-29).

Sandbox only (connect.squareupsandbox.com) with Square's test card nonce: no real money, no real
people. The sandbox key is read from ~/.square_sandbox_token and never printed.
Writes outputs/scenario-tests/square_sandbox_seed.json (ids + what each case should do in Clicktide).
"""
import json, os, sys, uuid, urllib.request, urllib.error

BASE = "https://connect.squareupsandbox.com/v2"
TOKEN = open(os.path.expanduser("~/.square_sandbox_token")).read().strip()
assert TOKEN.startswith("EAAA"), "sandbox key missing"
H = {"Authorization": "Bearer " + TOKEN, "Square-Version": "2024-01-18", "Content-Type": "application/json"}
OUT = sys.argv[1]


def call(method, path, body=None):
    req = urllib.request.Request(BASE + path, method=method, headers=H, data=json.dumps(body).encode() if body is not None else None)
    try:
        return json.loads(urllib.request.urlopen(req, timeout=30).read() or b"{}")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{method} {path} -> {e.code} {e.read()[:300]}")


loc = call("GET", "/locations")["locations"][0]["id"]
assert "sandbox" in BASE


def customer(given, family, email=None, phone=None, addr=None):
    body = {"idempotency_key": str(uuid.uuid4()), "given_name": given, "family_name": family, "reference_id": "clicktide-scenario"}
    if email: body["email_address"] = email
    if phone: body["phone_number"] = phone
    if addr: body["address"] = addr
    return call("POST", "/customers", body)["customer"]["id"]


def sale(cents, cust=None, cust_on_payment_only=False, pay=True, cash=False):
    order = {"location_id": loc, "line_items": [{"name": "Scenario item", "quantity": "1", "base_price_money": {"amount": cents, "currency": "USD"}}]}
    if cust and not cust_on_payment_only:
        order["customer_id"] = cust
    o = call("POST", "/orders", {"idempotency_key": str(uuid.uuid4()), "order": order})["order"]
    p = None
    if pay:
        body = {"idempotency_key": str(uuid.uuid4()), "amount_money": {"amount": cents, "currency": "USD"}, "order_id": o["id"], "location_id": loc, "autocomplete": True}
        if cash:
            body.update(source_id="CASH", cash_details={"buyer_supplied_money": {"amount": cents, "currency": "USD"}})
        else:
            body["source_id"] = "cnon:card-nonce-ok"
        if cust:
            body["customer_id"] = cust
        p = call("POST", "/payments", body)["payment"]["id"]
    return o["id"], p


cases = []
def case(key, expect, **kw):
    cases.append({"key": key, "expect": expect, **kw})

# Regular customers with email + phone, 1-3 sales each
regulars = [("Ava", "Scenario", 3), ("Ben", "Scenario", 2), ("Cara", "Scenario", 1), ("Dev", "Scenario", 2), ("Eli", "Scenario", 3)]
for i, (g, f, n) in enumerate(regulars):
    cid = customer(g, f, f"{g.lower()}.sq@scenario.example", f"+1212555{1100 + i}")
    ids = [sale(2500 + 500 * k, cid) for k in range(n)]
    case(f"regular-{g}", f"1 customer, {n} visits, ${sum(25 + 5 * k for k in range(n))}", customer=cid, orders=[o for o, _ in ids], visits=n, spent=sum(25 + 5 * k for k in range(n)), email=f"{g.lower()}.sq@scenario.example")

cid = customer("Phoebe", "PhoneOnly", phone="+12125551199")
o, _ = sale(1800, cid)
case("phone-only", "matched by phone, 1 visit, $18", customer=cid, orders=[o], visits=1, spent=18, phone="2125551199")

cid = customer("Uma", "Upper", email="UMA.Upper@Scenario.Example")
o, _ = sale(2200, cid)
case("email-uppercase", "email normalised to lowercase, 1 visit", customer=cid, orders=[o], visits=1, spent=22, email="uma.upper@scenario.example")

cid = customer("Addie", "Address", email="addie.sq@scenario.example", addr={"address_line_1": "1 Test Way", "locality": "Hempstead", "administrative_district_level_1": "NY", "postal_code": "11550", "country": "US"})
o, _ = sale(3000, cid)
case("with-address", "mailing address captured", customer=cid, orders=[o], visits=1, spent=30, email="addie.sq@scenario.example", address=True)

cid = customer("Paula", "PaymentOnly", email="paula.sq@scenario.example")
o, _ = sale(2700, cid, cust_on_payment_only=True)
case("customer-on-payment-only", "QUESTION: customer attached to the payment but not the order", customer=cid, orders=[o], visits=1, spent=27, email="paula.sq@scenario.example")

o, _ = sale(900)
case("walk-in-card", "anonymous (no customer) -> counted as walk-in, no customer created", orders=[o])
o, _ = sale(600, cash=True)
case("walk-in-cash", "anonymous cash sale", orders=[o])

cid = customer("Rita", "Refund", email="rita.sq@scenario.example")
o, p = sale(4000, cid)
call("POST", "/refunds", {"idempotency_key": str(uuid.uuid4()), "payment_id": p, "amount_money": {"amount": 4000, "currency": "USD"}, "reason": "scenario full refund"})
case("full-refund", "QUESTION: fully refunded sale - should NOT count as a visit or $40", customer=cid, orders=[o], visits=0, spent=0, email="rita.sq@scenario.example")

cid = customer("Otto", "Open", email="otto.sq@scenario.example")
o, _ = sale(5000, cid, pay=False)
case("unpaid-open-order", "not completed -> ignored", customer=cid, orders=[o], visits=0, spent=0, email="otto.sq@scenario.example")

c1 = customer("Dana", "Dupe", email="dana.dupe@scenario.example", phone="+12125551177")
c2 = customer("Dana", "Dupe", email="DANA.DUPE@scenario.example")
o1, _ = sale(2000, c1); o2, _ = sale(2100, c2)
case("duplicate-square-profiles", "two Square profiles, same person -> ONE Clicktide customer with 2 visits", customer=c1, orders=[o1, o2], visits=2, spent=41, email="dana.dupe@scenario.example")

json.dump({"location": loc, "cases": cases}, open(OUT, "w"), indent=1)
print(f"sandbox seeded: {len(cases)} cases, location {loc}")
