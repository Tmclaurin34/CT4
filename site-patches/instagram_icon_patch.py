#!/usr/bin/env python3
"""Instagram glyph on the "Connect Instagram" / "Refresh from Instagram" buttons (PREVIEW, 2026-11-29).
Needs instagram_connect_patch.py. Uses the standard Instagram glyph (rounded square, lens, flash dot),
one colour (the button's text colour, black on the dashboard), unmodified and placed before the words,
as Meta's brand guidelines allow for a connect button. Idempotent (MARK).
Usage: python3 site-patches/instagram_icon_patch.py <index.html>
"""
import sys

MARK = "ct-ig-glyph"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)
if "/* ct-instagram */" not in s:
    sys.exit("run instagram_connect_patch.py first")

GLYPH = ('<svg class="' + MARK + '" aria-hidden="true" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
         'stroke-width="2" style="vertical-align:-3px;margin-right:6px"><rect x="2.5" y="2.5" width="19" height="19" rx="5.5"/>'
         '<circle cx="12" cy="12" r="4.3"/><circle cx="17.4" cy="6.6" r="1.1" fill="currentColor" stroke="none"/></svg>')

for label in ("Connect Instagram", "Refresh from Instagram"):
    old = 'onclick="ctamIgStart()">' + label + '</button>'
    if s.count(old) != 1:
        sys.exit("button not found: " + label)
    s = s.replace(old, 'onclick="ctamIgStart()">' + GLYPH + label + '</button>')
open(path, "w", encoding="utf-8").write(s)
print("patched")
