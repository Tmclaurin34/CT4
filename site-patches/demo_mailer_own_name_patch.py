#!/usr/bin/env python3
"""Demo: a prospect's own website wins over the sample business (PREVIEW, 2026-11-29).
Owner: "why does it say June's Beauty Bar on it". In the demo the sample business ("June's Beauty
Bar", a salon, Clicktide's icon as logo) overrode what the website reader found, so anyone trying
the demo with THEIR website got a mailer named June's Beauty Bar with salon wording. While the demo
still has the stock sample business, the mailer now uses the website's own name, type and logo.
A name entered in the demo sign-up is kept. Real accounts are unchanged.
Idempotent (MARK). Usage: python3 site-patches/demo_mailer_own_name_patch.py <index.html>
"""
import sys

MARK = "/*ct-demo-own-name*/"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        sys.exit(f"anchor found {c} times (want {n}): {old[:80]}")
    s = s.replace(old, new)


rep("function ctamType(){", MARK + "\nfunction ctamDemoStock(){return typeof DEMO!==\"undefined\"&&DEMO&&!!(CTAM.scan&&CTAM.scan.business_name)&&typeof bizLock!==\"undefined\"&&bizLock&&bizLock.business_name===\"June's Beauty Bar\";}\nfunction ctamType(){")
rep(' var own=String((typeof bizLock!=="undefined"&&bizLock&&bizLock.business_type)||"").toLowerCase();',
    ' var own=ctamDemoStock()?"":String((typeof bizLock!=="undefined"&&bizLock&&bizLock.business_type)||"").toLowerCase();')
rep('var name=ctamEsc((bizLock&&bizLock.business_name)||sc.business_name||"Your business");',
    'var name=ctamEsc((ctamDemoStock()&&sc.business_name)||(bizLock&&bizLock.business_name)||sc.business_name||"Your business");', 2)
rep('var logoU=(typeof brandLogoUrl!=="undefined"&&brandLogoUrl)||(bizLock&&bizLock.logo_url)||(sc.logo&&(sc.logo.enhanced||sc.logo.url))||"";',
    'var logoU=(ctamDemoStock()?((sc.logo&&(sc.logo.enhanced||sc.logo.url))||""):"")||(!ctamDemoStock()&&((typeof brandLogoUrl!=="undefined"&&brandLogoUrl)||(bizLock&&bizLock.logo_url)))||(sc.logo&&(sc.logo.enhanced||sc.logo.url))||"";', 2)
open(path, "w", encoding="utf-8").write(s)
print("patched")
