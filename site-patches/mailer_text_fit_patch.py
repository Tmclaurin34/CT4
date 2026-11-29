#!/usr/bin/env python3
"""Mailer text that fits (PREVIEW, 2026-11-29). Found on gbny.com.

1. The "New" headline on the address panel used the first menu item / product name as is, e.g.
   "Adidas x Pharrell Williams Virginia Adistar Jellyf". Long names (more than 26 characters or
   5 words) now fall back to a short line that fits the business type ("New arrivals",
   "New on the menu", ...). Short names like "Catering" are still used.
2. Product and menu names were cut mid-word ("...Waterproof Boot - Non Ad"): the website reader
   stops at 50 characters. Names are now trimmed back to the last whole word (and a dangling
   " -", "," or "x" is dropped), max 40 characters, with "…" when shortened.
Idempotent (MARK). Usage: python3 site-patches/mailer_text_fit_patch.py <index.html>
"""
import sys

MARK = "/*ct-text-fit*/"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)


def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"anchor found {n} times: {old[:80]}")
    s = s.replace(old, new)


HELPERS = MARK + r'''
function ctamTrimName(t,max){t=String(t||"").replace(/\s+/g," ").trim();max=max||40;
 var cut=t.length>=48; // the website reader stops at 50 characters: the last word may be half a word
 if(cut){var i=t.lastIndexOf(" ");if(i>0)t=t.slice(0,i);}
 if(t.length>max){t=t.slice(0,max);var j=t.lastIndexOf(" ");if(j>0)t=t.slice(0,j);cut=true;}
 if(cut&&(t.match(/\(/g)||[]).length>(t.match(/\)/g)||[]).length)t=t.slice(0,t.lastIndexOf("(")); // no half-open "(4"
 t=t.replace(/(\s+(x|&|\+|-|–|—|with|and))+$/i,"").replace(/[\s,;:\-–—]+$/,"").trim();
 return cut?t+"…":t;}
function ctamHeadName(raw,type){var n=String(raw||"").replace(/\s+/g," ").trim();
 var fall={retail:"New arrivals",restaurant:"New on the menu",cafe:"New on the menu",salon:"Our newest look",nails:"Our newest looks",gym:"New classes",auto:"New services"}[type]||"Something new";
 return (!n||n.length>26||n.split(" ").length>5)?fall:ctamEsc(n);}
function ctamType('''
rep("function ctamType(", HELPERS)
rep('newName=svc[0]?ctamEsc(svc[0].name):"Our newest look"', 'newName=ctamHeadName(svc[0]&&svc[0].name,type)')
# The small "New" label only sits over a real item name; over "New arrivals" etc. it would say "new" twice.
rep('(svc.length?"New":"Inside, just for you")',
    '(svc.length&&!/^(new|our newest|something new)/i.test(newName)?"New":"Inside, just for you")')
rep('svc.slice(0,6).map(function(x){return ctamEsc(x.name)+(x.price?", "+ctamEsc(x.price):"");})',
    'svc.slice(0,6).map(function(x){return ctamEsc(ctamTrimName(x.name))+(x.price?", "+ctamEsc(x.price):"");})')
rep("""svc.slice(0,6).map(function(x){return ctamEsc(x.name)+(x.price?' <b>'+ctamEsc(x.price)+'</b>':"");})""",
    """svc.slice(0,6).map(function(x){return ctamEsc(ctamTrimName(x.name))+(x.price?' <b>'+ctamEsc(x.price)+'</b>':"");})""")
open(path, "w", encoding="utf-8").write(s)
print("patched")
