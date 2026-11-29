#!/usr/bin/env python3
"""Clicktide cost model (2026-11-29): what one business costs us per month on each plan, vs. the price.
Usage: python3 build_cost_model.py <out.xlsx>"""
import sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.comments import Comment

OUT = sys.argv[1]
wb = Workbook()
F = "Arial"
BLUE = Font(name=F, color="0000FF")
BLK = Font(name=F)
BOLD = Font(name=F, bold=True)
H = Font(name=F, bold=True, color="FFFFFF")
HFILL = PatternFill("solid", fgColor="1F2937")
KEY = PatternFill("solid", fgColor="FFFF00")
TOT = PatternFill("solid", fgColor="F1F2F4")
thin = Side(style="thin", color="D9D9D9")
BOX = Border(bottom=thin)
USD = '$#,##0.00;($#,##0.00);-'
USD4 = '$#,##0.0000;($#,##0.0000);-'
PCT = '0.0%;(0.0%);-'
NUM = '#,##0;(#,##0);-'


def header(ws, row, cols):
    for i, c in enumerate(cols, 1):
        x = ws.cell(row=row, column=i, value=c)
        x.font, x.fill, x.alignment = H, HFILL, Alignment(wrap_text=True, vertical="center")


def widths(ws, ws_widths):
    for col, w in ws_widths.items():
        ws.column_dimensions[col].width = w


# ---------------- Unit costs ----------------
u = wb.active
u.title = "Unit costs"
u["A1"] = "Unit costs: what each action costs Clicktide (blue = editable input)"
u["A1"].font = Font(name=F, bold=True, size=13)
u["A2"] = "Checked 2026-11-29. 'Confirmed' = vendor's own page/docs or Clicktide's own logs; 'Estimate' = third-party source or our assumption: verify before relying on it."
u["A2"].font = Font(name=F, italic=True, color="646A73")
header(u, 4, ["Key", "Cost item", "Unit", "Cost per unit (USD)", "Confidence", "Source / how it was worked out"])
UNITS = [
    ("email", "Customer email (Resend, over the plan's included volume)", "per email", 0.0009, "Confirmed", "Resend Pro: $20/mo incl. 50,000, then $0.90 per 1,000 (resend.com/pricing)."),
    ("sms", "Customer text (Twilio, US long code, ~1.2 segments avg incl. carrier fee)", "per text", 0.0136, "Estimate", "Twilio ~$0.0083/segment + ~$0.003 carrier fee (third-party guides; verify on twilio.com/en-us/sms/pricing/us). x1.2 segments for opt-out wording."),
    ("maya", "Maya answer (Claude Opus 5.5, prompt cached)", "per answer", 0.0100, "Confirmed", "Clicktide's own logs: ~8,900 cached tokens + ~30 new + ~190 out. Opus 5.5 $4/$20 per MTok, cache read $0.20, cache write $5. Cached ~$0.006, first of a burst ~$0.048 -> ~$0.01 average."),
    ("ai_suggest", "AI campaign suggestions run (Claude Haiku 5.5)", "per run", 0.0100, "Estimate", "Haiku 5.5 $0.10/$0.50 per MTok; ~20-40K tokens per run. Not yet measured in logs."),
    ("ai_write", "'Write with AI' draft (Claude Haiku 4.5 via ai-proxy)", "per draft", 0.0050, "Estimate", "ai-proxy still uses claude-haiku-4-5 (about 10x Haiku 5.5's price); max 600 output tokens. Switching to Haiku 5.5 would cut this ~90%."),
    ("scan", "Website read for the mailer (pages + AI photo sorting + photo copies)", "per new website", 0.0200, "Estimate", "Up to 40 pages / 80 images, Haiku 5.5 vision. Re-reads within 7 days are cached (free)."),
    ("ig", "Instagram photo import (AI sorting + photo copies)", "per import", 0.0100, "Estimate", "Up to 12 photos, Haiku 5.5."),
    ("enhance", "Photo sharpening for print (Cloudinary)", "per photo", 0.0500, "Estimate", "Cloudinary credits; only photos too small to print sharp."),
    ("addr", "Mailing-address check (Google Address Validation)", "per check", 0.0170, "Confirmed", "Google Maps Platform: first 5,000/mo free, then $17 per 1,000 (Pro SKU)."),
    ("postcard", "Postcard 4x6 First Class, printed + mailed (Lob, Developer plan)", "per postcard", 0.9090, "Confirmed", "Lob pricing details, effective 2026-11-01: $0.909 Developer; $0.649 / $0.619 on $260 / $550-a-month plans."),
    ("phone_no", "Business's own texting number (Twilio)", "per business per month", 1.15, "Estimate", "Twilio US long code list price; verify."),
    ("tendlc_mo", "Business's texting registration, monthly (10DLC campaign)", "per business per month", 10.00, "Confirmed", "Twilio support: standard campaign $10/mo (sole-proprietor campaign $2/mo)."),
    ("tendlc_once", "Business's texting registration, one-time (brand $46 + campaign vetting $15)", "per business, once", 61.00, "Confirmed", "Twilio support (TCR fees from 2025-08-01). Low-volume brand would be $4.50 instead of $46."),
    ("card_pct", "Card processing on the subscription (Stripe)", "% of charge", 0.029, "Confirmed", "Stripe standard 2.9% + $0.30."),
    ("card_fixed", "Card processing fixed part (Stripe)", "per charge", 0.30, "Confirmed", "Stripe standard."),
    ("shop_pct", "Shopify billing fee (Shopify App Store installs)", "% of charge", 0.029, "Confirmed", "shopify.dev revenue share: 0% on first $1M lifetime app revenue, then 15%; all billing has a 2.9% processing fee."),
]
r = 5
for key, item, unit, cost, conf, src in UNITS:
    u.cell(row=r, column=1, value=key).font = BLK
    u.cell(row=r, column=2, value=item).font = BLK
    u.cell(row=r, column=3, value=unit).font = BLK
    c = u.cell(row=r, column=4, value=cost)
    c.font = BLUE
    c.number_format = '0.0%' if unit.startswith("%") else (USD4 if cost < 1 else USD)
    u.cell(row=r, column=5, value=conf).font = Font(name=F, color=("1E874F" if conf == "Confirmed" else "B45309"))
    u.cell(row=r, column=6, value=src).font = BLK
    u.cell(row=r, column=6).alignment = Alignment(wrap_text=True, vertical="top")
    for col in range(1, 7):
        u.cell(row=r, column=col).border = BOX
        if col < 6:
            u.cell(row=r, column=col).alignment = Alignment(vertical="top", wrap_text=(col == 2))
    r += 1
U_LAST = r - 1
widths(u, {"A": 13, "B": 48, "C": 22, "D": 16, "E": 12, "F": 80})


def UC(key):
    """Formula for a unit cost by key."""
    return f"INDEX('Unit costs'!$D$5:$D${U_LAST},MATCH(\"{key}\",'Unit costs'!$A$5:$A${U_LAST},0))"


# ---------------- Usage per plan ----------------
p = wb.create_sheet("Per business per month")
p["A1"] = "One business, one month: what it costs us on each plan (blue = editable usage assumption)"
p["A1"].font = Font(name=F, bold=True, size=13)
p["A2"] = "Usage numbers are assumptions for a typical business (texts assume the plan's whole included amount is used: worst case). Change them as real data comes in."
p["A2"].font = Font(name=F, italic=True, color="646A73")
header(p, 4, ["Line", "Unit cost key", "Local: qty", "Growth: qty", "Scale: qty", "Local: cost", "Growth: cost", "Scale: cost", "Why this number"])
p["A5"], p["C5"], p["D5"], p["E5"] = "Plan price", 79, 199, 349
for col in "CDE":
    p[f"{col}5"].font, p[f"{col}5"].number_format, p[f"{col}5"].fill = BLUE, USD, KEY
p["A5"].font = BOLD
p["I5"] = "Scale is $349 (owner decision 2026-11-29; was $449). The live site and Shopify plans still show $449 until they are updated after the Shopify review."
p["A6"], p["C6"], p["D6"], p["E6"] = "Share of businesses billed through Shopify (vs. Stripe)", 0.5, 0.5, 0.5
for col in "CDE":
    p[f"{col}6"].font, p[f"{col}6"].number_format, p[f"{col}6"].fill = BLUE, PCT, KEY
p["I6"] = "Shopify installs pay Shopify's 2.9%; web sign-ups pay Stripe's 2.9% + $0.30."
LINES = [
    ("Customer emails (win-back, welcome, address asks)", "email", 600, 1500, 3000, "About 2-5 emails per slipping or new customer per month."),
    ("Customer texts (included in the plan)", "sms", 0, 1500, 5000, "Local has no texting; Growth 1,500 and Scale 5,000 included (code: PLAN_SMS_LIMITS)."),
    ("Business's texting number", "phone_no", 0, 1, 1, "Each business texts from its own registered number."),
    ("Business's texting registration (monthly)", "tendlc_mo", 0, 1, 1, "Per-business 10DLC campaign fee."),
    ("Maya answers", "maya", 10, 20, 30, "Owner questions in the help chat."),
    ("AI campaign suggestions", "ai_suggest", 0, 0, 4, "Scale only, weekly."),
    ("'Write with AI' drafts", "ai_write", 5, 10, 20, "Campaign and email copy help."),
    ("Website re-reads", "scan", 1, 1, 1, "Mailer refresh; first read is in one-time costs."),
    ("Instagram imports / refreshes", "ig", 0, 1, 2, ""),
    ("Photo sharpening", "enhance", 1, 2, 3, "Only for small photos."),
    ("Mailing-address checks (beyond Google's 5,000 free/mo)", "addr", 0, 0, 0, "Free until all businesses together pass 5,000 a month."),
]
r = 7
for name, key, q1, q2, q3, why in LINES:
    p.cell(row=r, column=1, value=name).font = BLK
    p.cell(row=r, column=2, value=key).font = Font(name=F, color="646A73")
    for i, q in enumerate((q1, q2, q3)):
        c = p.cell(row=r, column=3 + i, value=q)
        c.font, c.number_format = BLUE, NUM
    for i, col in enumerate("CDE"):
        c = p.cell(row=r, column=6 + i, value=f"={col}{r}*{UC(key)}")
        c.font, c.number_format = BLK, USD
    p.cell(row=r, column=9, value=why).font = Font(name=F, color="646A73")
    for col in range(1, 10):
        p.cell(row=r, column=col).border = BOX
    r += 1
LAST = r - 1
S = r
p.cell(row=S, column=1, value="Usage costs per month").font = BOLD
for i, col in enumerate("FGH"):
    c = p.cell(row=S, column=6 + i, value=f"=SUM({col}7:{col}{LAST})")
    c.font, c.number_format, c.fill = BOLD, USD, TOT
pay = S + 1
p.cell(row=pay, column=1, value="Payment processing on the subscription").font = BLK
for i, (pc, col) in enumerate(zip("CDE", "FGH")):
    f = f"={pc}6*{pc}5*{UC('shop_pct')}+(1-{pc}6)*({pc}5*{UC('card_pct')}+{UC('card_fixed')})"
    c = p.cell(row=pay, column=6 + i, value=f)
    c.font, c.number_format = BLK, USD
p.cell(row=pay, column=9, value="Blend of Shopify 2.9% and Stripe 2.9% + $0.30 (row 6).").font = Font(name=F, color="646A73")
fix = pay + 1
p.cell(row=fix, column=1, value="Share of fixed costs per business").font = BLK
for i in range(3):
    c = p.cell(row=fix, column=6 + i, value="='Fixed monthly'!$C$14")
    c.font, c.number_format = Font(name=F, color="008000"), USD
p.cell(row=fix, column=9, value="Fixed monthly costs / number of paying businesses (Fixed monthly sheet).").font = Font(name=F, color="646A73")
tc = fix + 1
p.cell(row=tc, column=1, value="TOTAL COST per business per month").font = BOLD
for i, col in enumerate("FGH"):
    c = p.cell(row=tc, column=6 + i, value=f"={col}{S}+{col}{pay}+{col}{fix}")
    c.font, c.number_format, c.fill = BOLD, USD, TOT
pr = tc + 1
p.cell(row=pr, column=1, value="Profit per business per month (price - total cost)").font = BOLD
for i, (pc, col) in enumerate(zip("CDE", "FGH")):
    c = p.cell(row=pr, column=6 + i, value=f"={pc}5-{col}{tc}")
    c.font, c.number_format, c.fill = BOLD, USD, TOT
mg = pr + 1
p.cell(row=mg, column=1, value="Profit margin").font = BOLD
for i, (pc, col) in enumerate(zip("CDE", "FGH")):
    c = p.cell(row=mg, column=6 + i, value=f"=IF({pc}5=0,0,{col}{pr}/{pc}5)")
    c.font, c.number_format, c.fill = BOLD, PCT, TOT
once = mg + 2
p.cell(row=once, column=1, value="One-time cost to set up a new business").font = BOLD
ONE = [
    ("Website read + Instagram import at sign-up", f"={UC('scan')}+{UC('ig')}", f"={UC('scan')}+{UC('ig')}", f"={UC('scan')}+{UC('ig')}"),
    ("Texting registration (brand + campaign vetting)", "=0", f"={UC('tendlc_once')}", f"={UC('tendlc_once')}"),
]
r = once + 1
for name, f1, f2, f3 in ONE:
    p.cell(row=r, column=1, value=name).font = BLK
    for i, f in enumerate((f1, f2, f3)):
        c = p.cell(row=r, column=6 + i, value=f)
        c.font, c.number_format = BLK, USD
    r += 1
p.cell(row=r, column=1, value="One-time total").font = BOLD
for i, col in enumerate("FGH"):
    c = p.cell(row=r, column=6 + i, value=f"=SUM({col}{once+1}:{col}{r-1})")
    c.font, c.number_format, c.fill = BOLD, USD, TOT
ONCE_TOT = r
r += 1
p.cell(row=r, column=1, value="Months of profit to pay back the set-up").font = BLK
for i, col in enumerate("FGH"):
    c = p.cell(row=r, column=6 + i, value=f"=IF({col}{pr}<=0,\"never\",{col}{ONCE_TOT}/{col}{pr})")
    c.font, c.number_format = BLK, '0.0'
widths(p, {"A": 52, "B": 13, "C": 11, "D": 11, "E": 11, "F": 13, "G": 13, "H": 13, "I": 70})

# ---------------- Fixed monthly ----------------
fx = wb.create_sheet("Fixed monthly")
fx["A1"] = "Fixed monthly costs (paid whether we have 1 business or 100)"
fx["A1"].font = Font(name=F, bold=True, size=13)
header(fx, 3, ["Item", "Notes", "Cost per month"])
FIXED = [
    ("Supabase Pro + Small compute", "Database, functions, logins. $25 + ~$15 compute - $10 credit.", 30),
    ("Resend Pro (email)", "Includes 50,000 emails a month.", 20),
    ("Cloudinary (photo storage + sharpening)", "Free tier while small; Plus is $99/mo when we outgrow it.", 0),
    ("Twilio: Clicktide's own texting line + campaign", "Owner alerts; $10 campaign + number.", 11.15),
    ("Lob platform fee", "Developer plan $0; $260/mo plan lowers postcards to $0.649.", 0),
    ("Cloudflare (website hosting, bot check)", "Free plan.", 0),
    ("Domain(s)", "goclicktide.com etc., averaged.", 2),
    ("Health checks / monitoring", "healthchecks.io free tier.", 0),
    ("Demo & free-audit website reads (prospects)", "e.g. 200 prospect website reads a month at the per-read cost.", f"=200*{UC('scan')}"),
]
r = 4
for name, note, cost in FIXED:
    fx.cell(row=r, column=1, value=name).font = BLK
    fx.cell(row=r, column=2, value=note).font = Font(name=F, color="646A73")
    c = fx.cell(row=r, column=3, value=cost)
    c.font = BLUE if not str(cost).startswith("=") else BLK
    c.number_format = USD
    r += 1
fx.cell(row=r, column=1, value="Total fixed per month").font = BOLD
c = fx.cell(row=r, column=3, value=f"=SUM(C4:C{r-1})")
c.font, c.number_format, c.fill = BOLD, USD, TOT
FT = r  # row 13
fx.cell(row=FT + 1, column=1, value="Paying businesses (input)").font = BOLD
c = fx.cell(row=FT + 1, column=2, value=25)
c.font, c.fill = BLUE, KEY
fx.cell(row=FT + 1, column=3, value=f"=IF(B{FT+1}=0,0,C{FT}/B{FT+1})")
fx.cell(row=FT + 1, column=3).number_format = USD
fx.cell(row=FT + 1, column=3).font = BOLD
fx.cell(row=FT + 2, column=1, value="(C14 = fixed cost per business; it falls as more businesses sign up)").font = Font(name=F, italic=True, color="646A73")
widths(fx, {"A": 48, "B": 70, "C": 16})
assert FT + 1 == 14, FT

# ---------------- Pass-through ----------------
pt = wb.create_sheet("Paid by the business")
pt["A1"] = "Things the business pays for per use (from their wallet): our cost vs. what we charge"
pt["A1"].font = Font(name=F, bold=True, size=13)
header(pt, 3, ["Item", "We charge", "Our cost", "Wallet top-up fee share", "Profit per unit", "Margin", "Notes"])
PASS = [
    ("Postcard (4x6, First Class)", 1.50, f"={UC('postcard')}", "Wallet top-ups pay Stripe 2.9% + $0.30; spread over a $50 top-up that's ~3.5%."),
    ("Extra text beyond the plan", 0.05, f"={UC('sms')}", "SMS_OVERAGE_PRICE in campaign-runner."),
]
r = 4
for name, charge, cost, note in PASS:
    pt.cell(row=r, column=1, value=name).font = BLK
    c = pt.cell(row=r, column=2, value=charge); c.font, c.number_format = BLUE, USD
    c = pt.cell(row=r, column=3, value=cost); c.font, c.number_format = BLK, USD4
    c = pt.cell(row=r, column=4, value=f"=B{r}*({UC('card_pct')}+{UC('card_fixed')}/50)"); c.font, c.number_format = BLK, USD4
    c = pt.cell(row=r, column=5, value=f"=B{r}-C{r}-D{r}"); c.font, c.number_format = BOLD, USD4
    c = pt.cell(row=r, column=6, value=f"=IF(B{r}=0,0,E{r}/B{r})"); c.font, c.number_format = BOLD, PCT
    pt.cell(row=r, column=7, value=note).font = Font(name=F, color="646A73")
    r += 1
pt.cell(row=r + 1, column=1, value="Gifts: priced from real Printify cost by the nightly price audit (gift_price_rules); costs are kept server-side, so they're not repeated here.").font = Font(name=F, italic=True, color="646A73")
widths(pt, {"A": 34, "B": 12, "C": 12, "D": 20, "E": 15, "F": 10, "G": 70})

# ---------------- Notes ----------------
n = wb.create_sheet("Read me")
NOTES = [
    "How to use this",
    "1. Blue cells are inputs: change usage, prices or unit costs, and every total updates.",
    "2. 'Per business per month' shows cost, profit and margin per plan; 'Fixed monthly' spreads overhead over the number of paying businesses (yellow cell).",
    "3. 'Unit costs' marks each price Confirmed or Estimate. Check the estimates before final pricing.",
    "Prices used: Local $79, Growth $199, Scale $349 (changed from $449 on 2026-11-29).",
    "Biggest swing factors",
    "- Texts: included texts plus each business's own texting registration ($10/mo plus $61 once) are the largest cost on Growth and Scale.",
    "- Postcards and extra texts are paid by the business from its wallet, so they're profit, not cost.",
    "- AI is cheap per action (cents or less); 'Write with AI' still uses the older, pricier Haiku 4.5 and could be switched to Haiku 5.5.",
    "Not tracked automatically yet",
    "Clicktide doesn't yet record each paid call per business; these are unit prices x expected usage. Automatic cost tracking is on the after-Shopify list.",
]
for i, t in enumerate(NOTES, 1):
    c = n.cell(row=i, column=1, value=t)
    c.font = BOLD if not t[:1] in "123-C" or t in ("How to use this",) else BLK
n.column_dimensions["A"].width = 140
wb.move_sheet("Read me", offset=-4)
wb.move_sheet("Per business per month", offset=-2)
for ws in wb.worksheets:
    ws.sheet_view.showGridLines = False
wb.save(OUT)
print("saved", OUT)
