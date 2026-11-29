#!/usr/bin/env python3
"""Data for the Clicktide Financial Picture dashboard (2026-11-29).
Reads the assumptions straight from clicktide-cost-model.xlsx (same numbers as its formulas) and
writes four JSON files {rows, meta}. Usage: python3 build_dashboard_data.py <out_dir>"""
import json, os, sys
from openpyxl import load_workbook

OUT = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
wb = load_workbook(os.path.join(HERE, "clicktide-cost-model.xlsx"))
CODE = open(os.path.abspath(__file__)).read()

u = wb["Unit costs"]
K = {u.cell(r, 1).value: u.cell(r, 4).value for r in range(5, u.max_row + 1) if u.cell(r, 1).value}
p = wb["Per business per month"]
PRICE = {"Local": p["C5"].value, "Growth": p["D5"].value, "Scale": p["E5"].value}
SHOP = {"Local": p["C6"].value, "Growth": p["D6"].value, "Scale": p["E6"].value}
LINES = []
r = 7
while p.cell(r, 2).value:
    LINES.append((p.cell(r, 1).value, p.cell(r, 2).value, p.cell(r, 3).value, p.cell(r, 4).value, p.cell(r, 5).value))
    r += 1
fx = wb["Fixed monthly"]
FIXED_TOTAL = 0.0
for rr in range(4, 13):
    v = fx.cell(rr, 3).value
    FIXED_TOTAL += (200 * K["scan"]) if isinstance(v, str) else (v or 0)
N_BIZ = fx["B14"].value
FIXED_SHARE = FIXED_TOTAL / N_BIZ

GROUP = {"email": "Emails", "sms": "Included texts", "phone_no": "Texting number + registration",
         "tendlc_mo": "Texting number + registration", "tendlc_spread": "Texting number + registration", "sms_in": "Included texts", "maya": "AI (Maya, suggestions, writing)",
         "ai_suggest": "AI (Maya, suggestions, writing)", "ai_write": "AI (Maya, suggestions, writing)",
         "scan": "Website, Instagram, photos", "ig": "Website, Instagram, photos", "enhance": "Website, Instagram, photos",
         "addr": "Website, Instagram, photos"}
plans, lines = [], []
for i, plan in enumerate(("Local", "Growth", "Scale")):
    price = PRICE[plan]
    groups = {}
    for name, key, *q in LINES:
        groups[GROUP[key]] = groups.get(GROUP[key], 0) + q[i] * K[key]
    pay = SHOP[plan] * price * K["shop_pct"] + (1 - SHOP[plan]) * (price * K["card_pct"] + K["card_fixed"])
    usage = sum(groups.values())
    total = usage + pay + FIXED_SHARE
    plans.append({"plan": plan, "price": price, "usage_cost": round(usage, 2), "payment_fees": round(pay, 2),
                  "fixed_share": round(FIXED_SHARE, 2), "total_cost": round(total, 2),
                  "profit": round(price - total, 2), "margin": round((price - total) / price, 4)})
    for g, v in groups.items():
        lines.append({"plan": plan, "part": g, "amount": round(v, 2)})
    lines.append({"plan": plan, "part": "Payment fees", "amount": round(pay, 2)})
    lines.append({"plan": plan, "part": "Share of fixed costs", "amount": round(FIXED_SHARE, 2)})
    lines.append({"plan": plan, "part": "Profit", "amount": round(price - total, 2)})

ro = wb["Results & ROI"]
B = {ro.cell(rr, 1).value: ro.cell(rr, 2).value for rr in range(5, 16)}
slip, rate, base = ro["B5"].value, ro["B6"].value, ro["B7"].value
regshare, cardshare, offeruse, stay = ro["B8"].value, ro["B9"].value, ro["B10"].value, ro["B11"].value
cardprice, giftprice, giftm = ro["B12"].value, ro["B14"].value, ro["B15"].value
cardprofit = cardprice - K["postcard"] - cardprice * (K["card_pct"] + K["card_fixed"] / 50)
plan_total = {x["plan"]: x["total_cost"] for x in plans}
biz = []
for col in range(3, 9):
    name = ro.cell(17, col).value
    plan, cust, tick, iv, m, gifts = [ro.cell(rr, col).value for rr in range(18, 24)]
    regs = round(cust * slip); allc = round(regs / regshare); back = max(1, round(regs * rate)); extra = regs * (rate - base)
    credit = 0 if tick < 15 else max(5, round(tick * .1 / 5) * 5)
    p90 = extra * tick * (90 / iv) * m; p12 = extra * tick * (365 / iv) * stay * m
    cards = round(allc * cardshare)
    spend = PRICE[plan] + cards * cardprice + back * offeruse * credit + gifts * giftprice
    rev = PRICE[plan] + cards * cardprice + gifts * giftprice
    prof = PRICE[plan] - plan_total[plan] + cards * cardprofit + gifts * giftprice * giftm
    biz.append({"business": name, "plan": plan, "customers": cust, "ticket": tick, "customers_back": back,
                "truly_extra": round(extra, 1), "extra_profit_3mo": round(p90), "extra_profit_12mo": round(p12),
                "business_spends": round(spend), "return_3mo": round(p90 / spend, 1), "return_12mo": round(p12 / spend, 1),
                "clicktide_revenue": round(rev), "clicktide_profit": round(prof)})

avg_var = sum(b["clicktide_profit"] + FIXED_SHARE for b in biz) / len(biz)
avg_rev = sum(b["clicktide_revenue"] for b in biz) / len(biz)
growth = [{"businesses": n, "monthly_revenue": round(n * avg_rev), "monthly_profit": round(n * avg_var - FIXED_TOTAL)}
          for n in (10, 25, 50, 100, 200)]

meta = [{"label": "build_dashboard_data.py", "value": CODE, "type": "code", "lang": "python"},
        {"label": "Input", "value": "clicktide-cost-model.xlsx (Unit costs, Per business per month, Fixed monthly, Results & ROI)"}]
os.makedirs(OUT, exist_ok=True)
for name, rows in (("plans", plans), ("cost_parts", lines), ("business_types", biz), ("growth", growth)):
    json.dump({"rows": rows, "meta": meta}, open(os.path.join(OUT, name + ".json"), "w"), indent=1)
print(json.dumps({"plans": plans, "growth": growth, "fixed_total": round(FIXED_TOTAL, 2)}, indent=1))
