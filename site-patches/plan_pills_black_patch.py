#!/usr/bin/env python3
"""Sign-up "Choose Your Plan": feature tags green -> black (owner request 2026-11-28)."""
import sys, pathlib
p = pathlib.Path(sys.argv[1]); s = p.read_text(encoding="utf-8")
a = '<span style="font-size:10px;background:rgba(34,197,94,.08);border:1px solid rgba(34,197,94,.15);color:#22C55E;padding:2px 7px;border-radius:100px">✓ ${f}</span>'
b = '<span style="font-size:10px;background:rgba(16,18,21,.06);border:1px solid rgba(16,18,21,.15);color:#0F1115;padding:2px 7px;border-radius:100px">✓ ${f}</span>'
if b in s: print("already applied"); sys.exit(0)
assert s.count(a) == 1, "anchor"
p.write_text(s.replace(a, b), encoding="utf-8"); print("applied")
