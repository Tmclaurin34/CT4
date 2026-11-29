#!/usr/bin/env python3
"""Only real color codes reach the page's style code (PREVIEW, 2026-11-29). Security hardening.
Owner: "how do we make sure its secure". Found in review: the postcard front/back, the photo postcard,
the design swatches and the mailer insert the brand color into style="..." unchanged. Website colors
are already reduced to #rrggbb by site-brand-scan and all saved brand colors are hex today, so nothing
was exploitable, but a crafted value (e.g. from a hand-edited profile or browser storage) could add an
event handler. Now every entry point coerces the color to #rgb / #rrggbb, else a safe default.
Needs postcard_photo + auto_mailer patches. Idempotent (MARK).
Usage: python3 site-patches/safe_color_patch.py <index.html>
"""
import sys

MARK = "/*ct-safe-color*/"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)


def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        sys.exit(f"anchor found {n} times (want {count}): {old[:90]}")
    s = s.replace(old, new)


rep("function pcFront(design,color,logo,biz){", "function pcFront(design,color,logo,biz){color=ctSafeColor(color);")
rep("function pcPreviewCard(design,color,logo,biz,msg){", "function pcPreviewCard(design,color,logo,biz,msg){color=ctSafeColor(color);")
rep("function ctPcPhotoFront(ph,color,logo,biz){", "function ctPcPhotoFront(ph,color,logo,biz){color=ctSafeColor(color);")
rep("function pcSwatch(did,dl,color,sel){", "function pcSwatch(did,dl,color,sel){color=ctSafeColor(color);")
# The mailer (both renderers): the owner's saved color and the website's colors.
rep('var own=(localStorage.getItem("ct_brand_color")||"");', 'var own=ctSafeColor(localStorage.getItem("ct_brand_color")||"","");', count=2)
rep('var p=(own&&own.toUpperCase()!=="#FFD166")?own:((sc.colors||[])[0]||"#1f2937");',
    'var p=(own&&own.toUpperCase()!=="#FFD166")?own:ctSafeColor((sc.colors||[])[0],"#1f2937");', count=2)
# The helper, at the very top of the first inline script so every later script can use it.
first = s.find("<script>")
if first < 0:
    sys.exit("no <script> tag")
s = s[:first + len("<script>")] + "\n" + MARK + r'''
function ctSafeColor(c,fallback){c=String(c==null?"":c).trim();return /^#(?:[0-9a-f]{3}|[0-9a-f]{6})$/i.test(c)?c:(fallback===undefined?"#0B62D6":fallback);}''' + s[first + len("<script>"):]

open(path, "w", encoding="utf-8").write(s)
print("patched")
