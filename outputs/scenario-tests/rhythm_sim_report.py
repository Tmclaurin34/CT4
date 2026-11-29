#!/usr/bin/env python3
"""Scores rhythm_sim.py output: false positives / negatives by industry and by customer profile."""
import json, sys
from collections import defaultdict

rows = json.load(open(sys.argv[1]))
FLAG = ("drifting", "at_risk")


def score(rs):
    s = dict(ok=0, fp=0, bad=0, fn=0, gone=0, gone_risk=0, thin=0, thin_ok=0, thin2=0, thin2_ok=0, grey=0)
    for r in rs:
        e, t = r["engine"], r["truth"]
        flagged = e["base_status"] in FLAG
        action = flagged and e["confidence"] != "insufficient"
        if t == "ok":
            s["ok"] += 1; s["fp"] += action
        elif t in ("flag", "gone"):
            s["bad"] += 1; s["fn"] += not flagged
            if t == "gone":
                s["gone"] += 1; s["gone_risk"] += e["base_status"] == "at_risk"
        elif t == "thin":
            s["thin"] += 1; s["thin_ok"] += e["confidence"] == "insufficient"
        elif t == "thin2":
            s["thin2"] += 1; s["thin2_ok"] += e["confidence"] == "low"
        else:
            s["grey"] += 1
    s["fp_rate"] = s["fp"] / s["ok"] if s["ok"] else 0
    s["fn_rate"] = s["fn"] / s["bad"] if s["bad"] else 0
    s["balanced"] = 1 - (s["fp_rate"] + s["fn_rate"]) / 2
    return s


def pct(x):
    return f"{100 * x:.1f}%"


by_ind, by_prof = defaultdict(list), defaultdict(list)
for r in rows:
    by_ind[r["industry"]].append(r); by_prof[r["profile"]].append(r)

tot = score(rows)
print(f"ALL {len(rows)} customers: false positives {pct(tot['fp_rate'])} ({tot['fp']}/{tot['ok']}), "
      f"false negatives {pct(tot['fn_rate'])} ({tot['fn']}/{tot['bad']}), balanced accuracy {pct(tot['balanced'])}, "
      f"long-gone marked at risk {pct(tot['gone_risk'] / tot['gone'])}, one-visit = insufficient {pct(tot['thin_ok'] / tot['thin'])}, "
      f"two-visit = low confidence {pct(tot['thin2_ok'] / tot['thin2'])}, grey (not scored) {tot['grey']}")
# label-everyone-healthy baseline
n_ok, n_bad = tot["ok"], tot["bad"]
print(f"Baseline 'everyone healthy': plain accuracy {pct(n_ok / (n_ok + n_bad))} but balanced accuracy 50.0% (misses every overdue customer)")
print("\nBY INDUSTRY")
for k, rs in by_ind.items():
    s = score(rs)
    print(f"  {k:24s} FP {pct(s['fp_rate']):>6}  FN {pct(s['fn_rate']):>6}  balanced {pct(s['balanced']):>6}  gone->at risk {pct(s['gone_risk'] / max(1, s['gone'])):>6}")
print("\nBY CUSTOMER PROFILE")
for k, rs in by_prof.items():
    s = score(rs)
    truth = rs[0]["truth"]
    if truth == "ok":
        print(f"  {k:24s} n={len(rs):4d}  should be left alone -> wrongly flagged {pct(s['fp_rate'])}")
    elif truth in ("flag", "gone"):
        print(f"  {k:24s} n={len(rs):4d}  should be flagged     -> missed {pct(s['fn_rate'])}")
    elif truth == "thin":
        print(f"  {k:24s} n={len(rs):4d}  confidence 'insufficient' {pct(s['thin_ok'] / s['thin'])}")
    elif truth == "thin2":
        print(f"  {k:24s} n={len(rs):4d}  confidence 'low' {pct(s['thin2_ok'] / s['thin2'])}")
    else:
        st = defaultdict(int)
        for r in rs:
            st[r["engine"]["base_status"]] += 1
        print(f"  {k:24s} n={len(rs):4d}  (borderline, not scored) {dict(st)}")
# seasonal: how many would be held if the seasonal hint were used
sea = by_prof["seasonal_off_season"]
held = sum(1 for r in sea if r["engine"]["base_status"] in FLAG and r["engine"]["seasonal_hint"])
print(f"\nSeasonal off-season: flagged {sum(1 for r in sea if r['engine']['base_status'] in FLAG)}/{len(sea)}, of which seasonal_hint=true {held}")
# examples of steady false positives
ex = [r for r in by_prof["steady_on_time"] if r["engine"]["base_status"] in FLAG and r["engine"]["confidence"] != "insufficient"][:6]
for r in ex:
    e = r["engine"]
    print(f"  FP example {r['industry']}: true gap {r['iv']}d, engine gap {e['expected_interval']}d, away {e['days_since']}d, late after {e['drift_after_days']}d, conf {e['confidence']}, visits {len(set(r['days']))}")
ex = [r for r in by_prof["steady_late"] if r["engine"]["base_status"] not in FLAG][:6]
for r in ex:
    e = r["engine"]
    print(f"  FN example {r['industry']}: true gap {r['iv']}d, engine gap {e['expected_interval']}d, away {e['days_since']}d, late after {e['drift_after_days']}d, conf {e['confidence']}, visits {len(set(r['days']))}")
