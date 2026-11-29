#!/usr/bin/env python3
"""Clicktide rhythm engine: synthetic businesses with known ground truth (2026-11-29).

Generates 15 industries x 500 customers with deterministic seeds, runs every history through the
REAL engine function public.clicktide_rhythm_core (a pure, IMMUTABLE SQL function: read-only, no
rows written), and measures how often the engine agrees with the known truth.

Ground truth per customer (what a sensible owner would say today):
  ok      - still on their own rhythm (should NOT be chased)
  flag    - clearly overdue for THEM (should be flagged drifting / at risk)
  gone    - long gone (should be at risk)
  grey    - borderline (1.25-2.2x their gap): not scored
  thin    - one visit only: engine should say confidence "insufficient"
Usage: python3 rhythm_sim.py <path-to-q.sh> <out.json>
"""
import json, math, random, statistics, subprocess, sys, datetime as dt

Q, OUT = sys.argv[1], sys.argv[2]
TODAY = dt.date(2026, 11, 29)
SEED = 20261129
PER_BIZ = 500

INDUSTRIES = [  # (name, business_type sent to the engine, typical gaps in days for steady customers)
    ("Hair salon", "hair salon", [28, 42, 56, 84]),
    ("Barbershop", "barber", [7, 14, 21, 30]),
    ("Restaurant", "restaurant", [7, 14, 30, 45]),
    ("Coffee shop", "coffee shop", [1, 2, 3, 7]),
    ("Gym (attendance)", "gym", [2, 3, 7]),
    ("Nail salon", "nail salon", [14, 21, 28]),
    ("Pet grooming", "pet grooming", [28, 42, 56, 84]),
    ("Auto servicing", "auto repair", [90, 120, 180]),
    ("Dental", "dental office", [180]),
    ("Ecommerce", "online store", [30, 60, 90, 180]),
    ("Clothing retail", "clothing boutique", [30, 60, 90]),
    ("Grocery / convenience", "grocery", [3, 7, 14]),
    ("Subscription box", "subscription", [30]),
    ("Spa / wellness", "spa", [30, 60, 90]),
    ("Home services", "home services", [90, 180, 365]),
]
# profile, share of customers
PROFILES = [
    ("steady_on_time", .30), ("steady_late", .12), ("steady_gone", .08), ("steady_grey", .06),
    ("irregular_on_time", .08), ("irregular_gone", .04), ("speeding_up_late", .05), ("slowing_on_new_pace", .05),
    ("seasonal_off_season", .05), ("returned_after_break", .05), ("one_visit", .08), ("two_visits", .04),
]


def jitter(rng, iv, cv):
    return max(1, round(rng.lognormvariate(math.log(iv), cv)))


def history_backward(rng, last_ago, iv, cv, span, drop=0.03):
    """Visits going back from `last_ago` days ago with jittered gaps, until `span` days of history."""
    days, d = [last_ago], last_ago
    while True:
        d += jitter(rng, iv, cv)
        if d > span:
            break
        days.append(d)
    kept = [x for x in days if x == last_ago or rng.random() > drop]  # missing identities: some visits never reach us
    return kept


def customer(rng, profile, ivs):
    iv = rng.choice(ivs)
    span = rng.randint(180, 730)
    cv = .15
    truth, days = None, None
    if profile == "steady_on_time":
        since = round(iv * rng.uniform(.1, 1.1)); days = history_backward(rng, since, iv, cv, span); truth = "ok"
    elif profile == "steady_late":
        since = round(iv * rng.uniform(2.4, 4.0)); days = history_backward(rng, since, iv, cv, span + since); truth = "flag"
    elif profile == "steady_gone":
        since = round(iv * rng.uniform(5, 10)); days = history_backward(rng, since, iv, cv, span + since); truth = "gone"
    elif profile == "steady_grey":
        since = round(iv * rng.uniform(1.25, 2.2)); days = history_backward(rng, since, iv, cv, span + since); truth = "grey"
    elif profile == "irregular_on_time":
        since = round(iv * rng.uniform(.2, 1.0)); days = history_backward(rng, since, iv, .7, span); truth = "ok"
    elif profile == "irregular_gone":
        days0 = history_backward(rng, 0, iv, .7, span)
        gaps = sorted(b - a for a, b in zip(days0, days0[1:])) or [iv]
        since = round(max(gaps) * rng.uniform(3, 5)); days = [x + since for x in days0]; truth = "gone"
    elif profile == "speeding_up_late":  # old pace 2.5x slower, last 6 visits at the new pace, then missed 3+ new gaps
        new = iv; old = iv * 2.5
        since = round(new * rng.uniform(3, 4))
        recent = [since + round(new * k + rng.uniform(-.1, .1) * new) for k in range(6)]
        days = recent + [x for x in history_backward(rng, recent[-1] + round(old), old, cv, span + since)]
        truth = "flag"
    elif profile == "slowing_on_new_pace":  # was every iv, now every 2.5*iv for the last 4 visits; on time for the new pace
        new = iv * 2.5
        since = round(new * rng.uniform(.2, 1.0))
        recent = [since + round(new * k) for k in range(4)]
        days = recent + history_backward(rng, recent[-1] + iv, iv, cv, span + since)
        truth = "ok"
    elif profile == "seasonal_off_season":  # weekly-ish during Jun-Aug for 2 years, nothing since; it's November
        siv = min(iv, 14)
        days = []
        for year_ago in (0, 365):
            start, end = 90 + year_ago, 181 + year_ago
            d = start
            while d <= end:
                days.append(d); d += jitter(rng, siv, cv)
        truth = "ok"
    elif profile == "returned_after_break":
        since = round(iv * rng.uniform(.1, .8))
        brk = max(120, iv * 5)
        days = history_backward(rng, since, iv, cv, since + iv * 3)
        days += history_backward(rng, days[-1] + brk, iv, cv, span + brk)
        truth = "ok"
    elif profile == "one_visit":
        days = [rng.randint(5, 300)]; truth = "thin"
    elif profile == "two_visits":
        a = rng.randint(5, 120); days = [a, a + jitter(rng, iv, cv)]; truth = "thin2"
    # duplicate same-day purchases (5%) - the engine must merge them
    days = days + [x for x in days if rng.random() < .05]
    return iv, profile, truth, sorted(set(days)) if False else days


def biz_base(customers):
    meds = []
    for c in customers:
        ds = sorted(set(TODAY - dt.timedelta(days=x) for x in c["days"]))
        gaps = [(b - a).days for a, b in zip(ds, ds[1:])]
        if len(gaps) >= 3:
            meds.append(statistics.median(gaps))
    return (statistics.median(meds), "business") if len(meds) >= 5 else (30, "default")


def sql_batch(rows):
    vals = []
    for r in rows:
        arr = ",".join("'" + (TODAY - dt.timedelta(days=x)).isoformat() + "'" for x in r["days"])
        vals.append(f"('{r['k']}', array[{arr}]::date[], {r['base']}::numeric)")
    return ("select v.k, r.base_status, r.confidence, r.expected_interval, r.days_since, r.drift_after_days, "
            "r.at_risk_after_days, r.seasonal_hint, r.breaks_excluded from (values " + ",".join(vals) +
            ") v(k, d, b) cross join lateral public.clicktide_rhythm_core(v.d, 0, null, null, v.b, 'business', date '"
            + TODAY.isoformat() + "') r")


def main():
    rng = random.Random(SEED)
    allrows = []
    for name, btype, ivs in INDUSTRIES:
        custs = []
        for i in range(PER_BIZ):
            x, acc = rng.random(), 0
            for p, share in PROFILES:
                acc += share
                if x <= acc:
                    break
            iv, prof, truth, days = customer(rng, p, ivs)
            custs.append({"k": f"{name[:3]}{i}", "industry": name, "iv": iv, "profile": prof, "truth": truth, "days": days})
        base, src = biz_base(custs)
        for c in custs:
            c["base"] = round(base, 1)
        allrows += custs
    out = {}
    for i in range(0, len(allrows), 400):
        chunk = allrows[i:i + 400]
        res = subprocess.run([Q, sql_batch(chunk)], capture_output=True, text=True).stdout
        data = json.loads(res)
        if isinstance(data, dict):
            raise SystemExit("query failed: " + str(data)[:300])
        for r in data:
            out[r["k"]] = r
    for c in allrows:
        c["engine"] = out[c["k"]]
    json.dump(allrows, open(OUT, "w"))
    print(len(allrows), "customers scored")


main()
