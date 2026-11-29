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
    ("sms", "Customer text (Twilio, US long code, ~1.2 segments avg incl. carrier fee)", "per text", 0.0154, "Confirmed", "twilio.com/en-us/sms/pricing/us (Nov 2026): $0.0083 per segment + carrier fee (AT&T $0.0035, T-Mobile $0.0045, Verizon $0.005; ~$0.0045 avg) = ~$0.0128 per segment, x1.2 segments for opt-out wording."),
    ("maya", "Maya answer (Claude Opus 5.5, prompt cached)", "per answer", 0.0100, "Confirmed", "Clicktide's own logs: ~8,900 cached tokens + ~30 new + ~190 out. Opus 5.5 $4/$20 per MTok, cache read $0.20, cache write $5. Cached ~$0.006, first of a burst ~$0.048 -> ~$0.01 average."),
    ("ai_suggest", "AI campaign suggestions run (Claude Haiku 5.5)", "per run", 0.0100, "Estimate", "Haiku 5.5 $0.10/$0.50 per MTok; ~20-40K tokens per run. Not yet measured in logs."),
    ("ai_write", "'Write with AI' draft (Claude Haiku 4.5 via ai-proxy)", "per draft", 0.0050, "Estimate", "ai-proxy still uses claude-haiku-4-5 (about 10x Haiku 5.5's price); max 600 output tokens. Switching to Haiku 5.5 would cut this ~90%."),
    ("scan", "Website read for the mailer (pages + AI photo sorting + photo copies)", "per new website", 0.0200, "Estimate", "Up to 40 pages / 80 images, Haiku 5.5 vision. Re-reads within 7 days are cached (free)."),
    ("ig", "Instagram photo import (AI sorting + photo copies)", "per import", 0.0100, "Estimate", "Up to 12 photos, Haiku 5.5."),
    ("enhance", "Photo sharpening for print (Cloudinary)", "per photo", 0.0500, "Estimate", "Cloudinary credits; only photos too small to print sharp."),
    ("addr", "Mailing-address check (Google Address Validation)", "per check", 0.0170, "Confirmed", "Google Maps Platform: first 5,000/mo free, then $17 per 1,000 (Pro SKU)."),
    ("postcard", "Postcard 4x6 First Class, printed + mailed (Lob, Developer plan)", "per postcard", 0.9090, "Confirmed", "Lob pricing details, effective 2026-11-01: $0.909 Developer; $0.649 / $0.619 on $260 / $550-a-month plans."),
    ("phone_no", "Business's own texting number (Twilio)", "per business per month", 1.15, "Confirmed", "twilio.com/en-us/sms/pricing/us (Nov 2026): leased long code $1.15/month."),
    ("tendlc_mo", "Business's texting registration, monthly (10DLC campaign)", "per business per month", 10.00, "Confirmed", "Twilio support: standard campaign $10/mo (sole-proprietor campaign $2/mo)."),
    ("tendlc_once", "Business's texting registration, one-time (brand $46 + campaign vetting $15)", "per business, once", 61.00, "Confirmed", "Twilio support (TCR fees from 2025-08-01). Low-volume brand would be $4.50 instead of $46."),
    ("tendlc_spread", "Business's texting registration set-up, spread monthly ($61 / 12 months)", "per business per month", 5.08, "Estimate", "The $61 one-time fee divided over the 12 months we expect a business to stay. A business that leaves sooner costs more."),
    ("sms_in", "Customer reply or STOP text received (Twilio inbound)", "per text", 0.0083, "Estimate", "twilio.com/en-us/sms/pricing/us: inbound $0.0083 per segment; carrier fees on inbound not counted."),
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
    ("Customer emails (win-back, welcome, address asks)", "email", 300, 1500, 3000, "About 2-5 emails per slipping or new customer per month."),
    ("Customer texts (included in the plan)", "sms", 0, 500, 1000, "Owner decision 2026-11-29: Local no texting; Growth 500, Scale 1,000 included (was 1,500 / 5,000; live PLAN_SMS_LIMITS changes after Shopify)."),
    ("Business's texting number", "phone_no", 0, 1, 1, "Each business texts from its own registered number."),
    ("Business's texting registration (monthly)", "tendlc_mo", 0, 1, 1, "Per-business 10DLC campaign fee."),
    ("Texting registration set-up, spread monthly", "tendlc_spread", 0, 1, 1, "The one-time $61 spread over 12 months so it counts against the price."),
    ("Customer replies and STOP texts received", "sms_in", 0, 25, 50, "About 5% of sent texts get a reply or STOP."),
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

# ---------------- Realistic vs worst case ----------------
rc = wb.create_sheet("Realistic vs worst case")
rc["A1"] = "Realistic case next to the worst case (blue = editable assumption, yellow = the ones that move the answer most)"
rc["A1"].font = Font(name=F, bold=True, size=13)
rc["A2"] = "Worst case = 'Per business per month' (every included text used, set-up spread over 12 months, no sign-up cost). Realistic = Claude's estimate, 2026-11-29; replace with real data when it comes in."
rc["A2"].font = Font(name=F, italic=True, color="646A73")
header(rc, 4, ["Assumption", "Value", "Why"])
ASSUME = [
    ("Share of included texts a business actually uses", 0.85, PCT, True, "With 500 / 1,000 included, most businesses use most of them (a 600-customer salon sends ~445 a month). Extra texts are paid at $0.05, not counted here."),
    ("Customer replies + STOP texts, as a share of sent texts", 0.05, PCT, False, "Same 5% as the worst case."),
    ("Months a business stays (average)", 24, NUM, True, "About 4% cancel each month. Shorter stays make set-up and sign-up costs heavier."),
    ("Cost to sign up one business (ads, prospect postcards, free trial)", 150, USD, True, "Estimate; spread over the months a business stays."),
    ("Plan mix: share of businesses on Local", 0.30, PCT, False, ""),
    ("Plan mix: share on Growth", 0.50, PCT, False, ""),
    ("Plan mix: share on Scale", 0.20, PCT, False, "The three shares should add up to 100%."),
]
A = {}
r = 5
for name, val, fmt, key, why in ASSUME:
    rc.cell(row=r, column=1, value=name).font = BLK
    c = rc.cell(row=r, column=2, value=val)
    c.font, c.number_format = BLUE, fmt
    if key:
        c.fill = KEY
    rc.cell(row=r, column=3, value=why).font = Font(name=F, color="646A73")
    for col in range(1, 4):
        rc.cell(row=r, column=col).border = BOX
    A[len(A)] = f"$B${r}"
    r += 1
USE, REPLY, LIFE, CAC, MIXL, MIXG, MIXS = (A[i] for i in range(7))
rc.cell(row=r, column=1, value="Plan mix total (should be 100%)").font = Font(name=F, color="646A73")
c = rc.cell(row=r, column=2, value=f"={MIXL}+{MIXG}+{MIXS}")
c.font, c.number_format = BLK, PCT

KROW = {key: 7 + i for i, (_, key, *_) in enumerate(LINES)}
PB = "'Per business per month'!"
TXT_ONCE = once + 2  # one-time texting registration row on that sheet
t0 = r + 2
header(rc, t0, ["Per business per month", "", "Local", "Growth", "Scale"])
ROWS = [
    ("Price", lambda pc, col: f"={PB}{pc}5", USD),
    ("Worst case: our cost", lambda pc, col: f"={PB}{col}{tc}", USD),
    ("Worst case: margin", None, PCT),
    ("Texts sent (realistic)", lambda pc, col: f"={PB}{pc}{KROW['sms']}*{USE}", NUM),
    ("Realistic: our cost (vendors)", None, USD),
    ("Realistic: margin before sign-up cost", None, PCT),
    ("Sign-up cost spread monthly", lambda pc, col: f"={CAC}/{LIFE}", USD),
    ("Realistic: profit after sign-up cost", None, USD),
    ("Realistic: margin after sign-up cost", None, PCT),
]
R = {}
for i, (name, _, _) in enumerate(ROWS):
    R[name] = t0 + 1 + i
for i, (name, fn, fmt) in enumerate(ROWS):
    rr = t0 + 1 + i
    bold = "margin" in name or "profit" in name
    rc.cell(row=rr, column=1, value=name).font = BOLD if bold else BLK
    for j, (pc, col, out) in enumerate(zip("CDE", "FGH", "CDE")):
        if fn:
            f = fn(pc, col)
        elif name == "Worst case: margin":
            f = f"=IF({out}{R['Price']}=0,0,({out}{R['Price']}-{out}{R['Worst case: our cost']})/{out}{R['Price']})"
        elif name == "Realistic: our cost (vendors)":
            # worst-case cost, minus worst-case texts, replies and 12-month set-up share, plus realistic ones
            f = (f"={out}{R['Worst case: our cost']}-{PB}{col}{KROW['sms']}-{PB}{col}{KROW['sms_in']}-{PB}{col}{KROW['tendlc_spread']}"
                 f"+{out}{R['Texts sent (realistic)']}*{UC('sms')}+{out}{R['Texts sent (realistic)']}*{REPLY}*{UC('sms_in')}"
                 f"+{PB}{col}{TXT_ONCE}/{LIFE}")
        elif name == "Realistic: margin before sign-up cost":
            f = f"=IF({out}{R['Price']}=0,0,({out}{R['Price']}-{out}{R['Realistic: our cost (vendors)']})/{out}{R['Price']})"
        elif name == "Realistic: profit after sign-up cost":
            f = f"={out}{R['Price']}-{out}{R['Realistic: our cost (vendors)']}-{out}{R['Sign-up cost spread monthly']}"
        else:
            f = f"=IF({out}{R['Price']}=0,0,{out}{R['Realistic: profit after sign-up cost']}/{out}{R['Price']})"
        c = rc.cell(row=rr, column=3 + j, value=f)
        c.font, c.number_format = (BOLD if bold else BLK), fmt
        if bold:
            c.fill = TOT
    for col in range(1, 6):
        rc.cell(row=rr, column=col).border = BOX

m0 = t0 + len(ROWS) + 2
header(rc, m0, ["With the plan mix above", "", "Monthly revenue", "Monthly profit (realistic)", "Monthly profit (worst case)"])
MIX = f"{MIXL},{MIXG},{MIXS}"
avgp = f"({MIXL}*C{R['Price']}+{MIXG}*D{R['Price']}+{MIXS}*E{R['Price']})"
avgr = f"({MIXL}*C{R['Realistic: profit after sign-up cost']}+{MIXG}*D{R['Realistic: profit after sign-up cost']}+{MIXS}*E{R['Realistic: profit after sign-up cost']})"
avgw = (f"({MIXL}*(C{R['Price']}-C{R['Worst case: our cost']})+{MIXG}*(D{R['Price']}-D{R['Worst case: our cost']})"
        f"+{MIXS}*(E{R['Price']}-E{R['Worst case: our cost']}))")
FIXSH, FIXT = "'Fixed monthly'!$C$14", "'Fixed monthly'!$C$13"
for i, nb in enumerate((10, 25, 50, 100, 200)):
    rr = m0 + 1 + i
    c = rc.cell(row=rr, column=1, value=nb)
    c.font, c.number_format = BLUE, '#,##0" businesses"'
    # per-business profits include a fixed share sized for the Fixed monthly sheet's count; add it back, then take the real fixed total once
    for j, f in enumerate((f"=A{rr}*{avgp}", f"=A{rr}*({avgr}+{FIXSH})-{FIXT}", f"=A{rr}*({avgw}+{FIXSH})-{FIXT}")):
        c = rc.cell(row=rr, column=3 + j, value=f)
        c.font, c.number_format = (BOLD if j == 1 else BLK), '$#,##0;($#,##0);-'
    for col in range(1, 6):
        rc.cell(row=rr, column=col).border = BOX
note = m0 + 7
rc.cell(row=note, column=1, value="Subscriptions only: postcard and gift profit would come on top. Not counted: the owner's own time and support, refunds, taxes.").font = Font(name=F, italic=True, color="646A73")
widths(rc, {"A": 62, "B": 12, "C": 18, "D": 24, "E": 26})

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

# ---------------- Results & ROI ----------------
ro = wb.create_sheet("Results & ROI")
ro["A1"] = "What a business gets back, what it spends, and what Clicktide makes (per month; blue = editable)"
ro["A1"].font = Font(name=F, bold=True, size=13)
ro["A2"] = "Same math as the 'Your win-back plan is ready' card. 'Truly extra' = came back after a message minus those who'd have come back anyway. Planning numbers, not proven yet."
ro["A2"].font = Font(name=F, italic=True, color="646A73")
ro["A4"] = "Assumptions (all businesses)"
ro["A4"].font = BOLD
ASSUME = [
    ("Share of the customer list that becomes a slipping regular each month", 0.06, PCT, "slip"),
    ("Slipping regulars who come back after Clicktide's messages", 0.13, PCT, "rate"),
    ("...who would have come back anyway (no messages)", 0.077, PCT, "base"),
    ("Regulars among all slipping customers", 0.62, PCT, "regshare"),
    ("Slipping customers who get a postcard", 0.40, PCT, "cardshare"),
    ("Customers who come back and use the offer", 0.55, PCT, "offeruse"),
    ("Share of won-back customers who stay a full year (12-month view)", 0.50, PCT, "stay"),
    ("Postcard price to the business", 1.50, USD, "cardprice"),
    ("Our profit per postcard (Paid by the business sheet)", "='Paid by the business'!E4", USD, "cardprofit"),
    ("Average approved gift price", 12, USD, "giftprice"),
    ("Our margin on gifts (gift_price_rules minimum)", 0.10, PCT, "giftmargin"),
]
A = {}
r = 5
for label, val, fmt, key in ASSUME:
    ro.cell(row=r, column=1, value=label).font = BLK
    c = ro.cell(row=r, column=2, value=val)
    c.font = BLK if str(val).startswith("=") else BLUE
    if str(val).startswith("="):
        c.font = Font(name=F, color="008000")
    c.number_format = fmt
    A[key] = f"$B${r}"
    r += 1
r += 1
ro.cell(row=r, column=1, value="Business").font = BOLD
TYPES = [  # customers must fit the plan's limit: Local 200, Growth 1,000, Scale unlimited
    ("Barbershop", "Local", 180, 35, 28, 0.60, 0),
    ("Coffee shop", "Growth", 800, 9, 10, 0.65, 2),
    ("Hair salon", "Growth", 600, 85, 35, 0.60, 2),
    ("Boutique", "Growth", 900, 70, 45, 0.45, 2),
    ("Restaurant", "Scale", 1500, 45, 21, 0.65, 2),
    ("Gym / studio", "Scale", 1200, 60, 7, 0.60, 2),
]
COLS = "CDEFGH"
HDR = r
header(ro, HDR, ["", "Notes"] + [t[0] for t in TYPES])
INPUT_ROWS = [
    ("Plan (Local / Growth / Scale)", "", 1, None),
    ("Customers on the list", "Plan limits: Local 200, Growth 1,000, Scale unlimited", 2, NUM),
    ("Average ticket / visit ($)", "", 3, USD),
    ("Usual days between visits", "Typical gaps: cafe 10, gym 7, restaurant 21, salon 35, retail 45", 4, NUM),
    ("Business's profit margin on sales", "Same as the plan card's margin by business type", 5, PCT),
    ("Approved gifts per month", "Gifts always need the owner's OK", 6, NUM),
]
ROW = {}
r = HDR + 1
for label, note, idx, fmt in INPUT_ROWS:
    ro.cell(row=r, column=1, value=label).font = BLK
    ro.cell(row=r, column=2, value=note).font = Font(name=F, color="646A73")
    for j, t in enumerate(TYPES):
        c = ro.cell(row=r, column=3 + j, value=t[idx])
        c.font = BLUE
        if fmt:
            c.number_format = fmt
    ROW[idx] = r
    r += 1
PLANROW_PRICE, PLANROW_COST = 5, tc  # on 'Per business per month'
PB = "'Per business per month'"


def plan_lookup(col, what):
    rowref = PLANROW_PRICE if what == "price" else PLANROW_COST
    cols = ("C", "D", "E") if what == "price" else ("F", "G", "H")
    return (f'IF({col}{ROW[1]}="Local",{PB}!${cols[0]}${rowref},IF({col}{ROW[1]}="Growth",{PB}!${cols[1]}${rowref},'
            f'IF({col}{ROW[1]}="Scale",{PB}!${cols[2]}${rowref},0)))')


OUT_ROWS = [
    ("Slipping regulars this month", lambda c: f"=ROUND({c}{ROW[2]}*{A['slip']},0)", NUM, "regs"),
    ("All slipping customers (regulars + newer)", lambda c: f"=ROUND({c}{{regs}}/{A['regshare']},0)", NUM, "all"),
    ("Come back after a message", lambda c: f"=MAX(1,ROUND({c}{{regs}}*{A['rate']},0))", NUM, "back"),
    ("...truly extra (wouldn't have come back anyway)", lambda c: f"={c}{{regs}}*({A['rate']}-{A['base']})", '0.0', "extra"),
    ("Offer size ($ off; none if ticket under $15)", lambda c: f"=IF({c}{ROW[3]}<15,0,MAX(5,ROUND({c}{ROW[3]}*0.1/5,0)*5))", USD, "credit"),
    ("Extra profit for the business: 3-month view", lambda c: f"={c}{{extra}}*{c}{ROW[3]}*(90/{c}{ROW[4]})*{c}{ROW[5]}", USD, "p90"),
    ("Extra profit for the business: 12-month view", lambda c: f"={c}{{extra}}*{c}{ROW[3]}*(365/{c}{ROW[4]})*{A['stay']}*{c}{ROW[5]}", USD, "p12"),
    ("Plan price", lambda c: "=" + plan_lookup(c, "price"), USD, "price"),
    ("Postcards sent", lambda c: f"=ROUND({c}{{all}}*{A['cardshare']},0)", NUM, "cards"),
    ("Postcard spend", lambda c: f"={c}{{cards}}*{A['cardprice']}", USD, "cardspend"),
    ("Offers redeemed (cost to the business)", lambda c: f"={c}{{back}}*{A['offeruse']}*{c}{{credit}}", USD, "offerspend"),
    ("Gift spend", lambda c: f"={c}{ROW[6]}*{A['giftprice']}", USD, "giftspend"),
    ("TOTAL the business spends", lambda c: f"={c}{{price}}+{c}{{cardspend}}+{c}{{offerspend}}+{c}{{giftspend}}", USD, "spend"),
    ("Return: 3-month view (extra profit / spend)", lambda c: f"=IF({c}{{spend}}=0,0,{c}{{p90}}/{c}{{spend}})", '0.0"x"', "roi90"),
    ("Return: 12-month view", lambda c: f"=IF({c}{{spend}}=0,0,{c}{{p12}}/{c}{{spend}})", '0.0"x"', "roi12"),
    ("Clicktide revenue from this business", lambda c: f"={c}{{price}}+{c}{{cardspend}}+{c}{{giftspend}}", USD, "rev"),
    ("Clicktide cost for this business (plan cost)", lambda c: "=" + plan_lookup(c, "cost"), USD, "ourcost"),
    ("Clicktide PROFIT from this business", lambda c: f"={c}{{price}}-{c}{{ourcost}}+{c}{{cards}}*{A['cardprofit']}+{c}{{giftspend}}*{A['giftmargin']}", USD, "profit"),
]
r += 1
OR = {}
for label, fn, fmt, key in OUT_ROWS:
    OR[key] = r
    r += 1
for label, fn, fmt, key in OUT_ROWS:
    rr = OR[key]
    ro.cell(row=rr, column=1, value=label).font = BOLD if key in ("spend", "profit", "p90", "p12", "roi90", "roi12") else BLK
    for col in COLS:
        f = fn(col)
        for k2, v2 in OR.items():
            f = f.replace("{" + k2 + "}", str(v2))
        c = ro.cell(row=rr, column=COLS.index(col) + 3, value=f)
        c.font = BOLD if key in ("spend", "profit") else BLK
        c.number_format = fmt
        if key in ("spend", "profit", "roi90", "roi12"):
            c.fill = TOT
r += 1
ro.cell(row=r, column=1, value="How many businesses (input) x average Clicktide profit above = monthly profit").font = BOLD
c = ro.cell(row=r, column=2, value=50)
c.font, c.fill = BLUE, KEY
c = ro.cell(row=r, column=3, value=f"=B{r}*AVERAGE(C{OR['profit']}:H{OR['profit']})")
c.font, c.number_format, c.fill = BOLD, USD, TOT
widths(ro, {"A": 62, "B": 30, "C": 15, "D": 15, "E": 15, "F": 15, "G": 15, "H": 15})

# ---------------- Notes ----------------
n = wb.create_sheet("Read me")
NOTES = [
    "How to use this",
    "1. Blue cells are inputs: change usage, prices or unit costs, and every total updates.",
    "2. 'Results & ROI' shows what a business gets back, spends, and what Clicktide makes; change the business type columns (blue).",
    "3. 'Per business per month' shows cost, profit and margin per plan; 'Fixed monthly' spreads overhead over the number of paying businesses (yellow cell).",
    "4. 'Unit costs' marks each price Confirmed or Estimate. Check the estimates before final pricing.",
    "5. 'Realistic vs worst case' puts a realistic estimate (40% of texts used, 2-year stay, $150 to sign a business up) next to the worst case; change the yellow cells.",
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
    c.font = BOLD if not t[:1] in "12345-C" or t in ("How to use this",) else BLK
n.column_dimensions["A"].width = 140
ORDER = ["Read me", "Results & ROI", "Per business per month", "Realistic vs worst case", "Unit costs", "Fixed monthly", "Paid by the business"]
wb._sheets = [wb[n] for n in ORDER]
wb.active = 0
for ws in wb.worksheets:
    ws.sheet_view.showGridLines = False
wb.save(OUT)
print("saved", OUT)
