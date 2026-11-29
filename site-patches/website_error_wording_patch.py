#!/usr/bin/env python3
"""Friendlier website-reader errors on the mailer card (PREVIEW, 2026-11-29).
Owner: "fix the website not allowed wording". The reader answers "That website address isn't
allowed." when a site can't be found (a typo or an unregistered address fails its public-address
check) and for addresses with a login or an odd port. The card now explains what to do instead.
The live reader's own wording (site-brand-scan) is unchanged; same fix there after Shopify.
Idempotent (MARK). Usage: python3 site-patches/website_error_wording_patch.py <index.html>
"""
import sys

MARK = "/*ct-scan-err-words*/"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)

old = '''else CTAM.err=(d&&d.error)||"We couldn't read your website.";'''
new = '''else CTAM.err=ctamScanErr(d);'''
if s.count(old) != 1:
    sys.exit(f"anchor found {s.count(old)} times")
s = s.replace(old, new)

fn = MARK + r'''
function ctamScanErr(d){
 var code=String((d&&d.code)||""),msg=String((d&&d.error)||"");
 if(code==="blocked_host")return "We couldn't find that website. Check the address for typos, like yourbusiness.com.";
 if(code==="bad_url"&&/isn't allowed/i.test(msg))return "That address can't be used. Enter just your website, like yourbusiness.com.";
 if(code==="bad_url")return "That doesn't look like a website address. Try something like yourbusiness.com.";
 if(code==="not_html")return "That address isn't a web page. Enter your website's home page, like yourbusiness.com.";
 if(code==="redirects")return "That website keeps sending us somewhere else. Try its main address, like yourbusiness.com.";
 if(code==="timeout")return "That website took too long to answer. Try again in a minute.";
 return msg||"We couldn't read your website.";
}
async function ctAutoMailerLoad(){'''
if s.count("async function ctAutoMailerLoad(){") != 1:
    sys.exit("loader anchor missing")
s = s.replace("async function ctAutoMailerLoad(){", fn, 1)
open(path, "w", encoding="utf-8").write(s)
print("patched")
