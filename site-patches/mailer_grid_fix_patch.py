#!/usr/bin/env python3
"""Mailer inside panel: no empty hole in the photo grid (PREVIEW, 2026-11-29).
The 2-column grid ("Your favorites") could get 3 photos and leave the 4th spot blank. With an odd
number of photos the last one now spans both columns. Idempotent (MARK).
Usage: python3 site-patches/mailer_grid_fix_patch.py <index.html>"""
import sys

MARK = "/*ct-grid-odd*/"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)
old = """.slice(0,4).map(function(n){return '<div class="vst" '+bg(n)+'></div>';}).join("")"""
new = """.slice(0,4).map(function(n,i,a){""" + MARK + """return '<div class="vst" '+bg(n,(a.length%2&&i===a.length-1)?';grid-column:1/-1':'')+'></div>';}).join("")"""
if s.count(old) != 1:
    sys.exit(f"anchor found {s.count(old)} times")
open(path, "w", encoding="utf-8").write(s.replace(old, new))
print("patched")
