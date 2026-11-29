#!/usr/bin/env python3
"""Pitch: keeping a customer is easier and cheaper than getting a new one (PREVIEW, 2026-11-29).
Owner: "also remember to pitch that its easier and cheaper to keep a customer than to get a new one".
Figure: "5 to 25 times", research cited by Harvard Business Review (the HBR wording; the live homepage's
"5-7x" stat gets aligned when the redesign goes live).
- new-home.html: one block right after "Most customers don't leave angry...".
- signup-preview.html: one sentence on the "Pick your plan" step.
Usage: python3 site-patches/keep_vs_new_pitch_patch.py <new-home.html | signup-preview.html> ...
Idempotent (MARK).
"""
import sys

MARK = "ct-keep-vs-new"

HOME_OLD = """    <h2>Most customers don't leave angry. <span>They just get busy, drift away, and nobody notices until they're gone.</span></h2>
  </div>"""
HOME_NEW = """    <h2>Most customers don't leave angry. <span>They just get busy, drift away, and nobody notices until they're gone.</span></h2>
    <div class="keep-pitch" data-mark="ct-keep-vs-new">
      <div class="kp-num">5–25×</div>
      <p>Getting a new customer costs <b>5 to 25 times more</b> than keeping one you already have. Your regulars are the cheapest growth you've got.</p>
      <small>Research cited by Harvard Business Review</small>
    </div>
  </div>"""
HOME_CSS_OLD = ".big-statement h2 span{color:var(--muted)}"
HOME_CSS_NEW = (".big-statement h2 span{color:var(--muted)}\n"
                "/* ct-keep-vs-new */.keep-pitch{max-width:640px;margin:44px auto 0;padding:26px 30px;border-radius:24px;background:var(--panel,#F6F7F9);text-align:center}"
                ".keep-pitch .kp-num{font-family:Nunito,sans-serif;font-weight:800;font-size:clamp(40px,6vw,56px);line-height:1;color:var(--ink,#0F1115)}"
                ".keep-pitch p{font-size:17px;line-height:1.5;margin:12px 0 8px;color:var(--ink,#0F1115)}"
                ".keep-pitch small{font-size:12.5px;color:var(--muted,#646A73)}")

SIGN_OLD = "One-time buyers are free on every plan. 30 days free, cancel anytime.</p>'+"
SIGN_NEW = ("One-time buyers are free on every plan. 30 days free, cancel anytime.</p>'+"
            "'<p class=\"lead\" data-mark=\"ct-keep-vs-new\" style=\"margin-top:-4px\">Keeping a regular costs <b>5 to 25 times less</b> than finding a new customer (research cited by Harvard Business Review).</p>'+")

for path in sys.argv[1:]:
    s = open(path, encoding="utf-8").read()
    if MARK in s:
        print(path, "already patched"); continue
    if HOME_OLD in s:
        assert s.count(HOME_OLD) == 1 and s.count(HOME_CSS_OLD) >= 1, "home anchors"
        s = s.replace(HOME_OLD, HOME_NEW).replace(HOME_CSS_OLD, HOME_CSS_NEW, 1)
    elif SIGN_OLD in s:
        assert s.count(SIGN_OLD) == 1, "signup anchor"
        s = s.replace(SIGN_OLD, SIGN_NEW)
    else:
        sys.exit(path + ": no anchor found")
    open(path, "w", encoding="utf-8").write(s)
    print(path, "patched")
