#!/usr/bin/env python3
"""STAGED campaign-runner change: print the "photo" postcard design (full-bleed website photo + logo + name).
Apply to a FRESHLY DOWNLOADED live campaign-runner index.ts (other sessions deploy this function):
  supabase functions download campaign-runner ... ; python3 02_runner_postcard_photo.py <index.ts>
Then diff, deploy, re-download and cmp. Unknown designs already print as "bold", so this is additive.
"""
import sys
p = sys.argv[1]; s = open(p).read()
if "design === \"photo\"" in s: print("already"); sys.exit(0)
def rep(a, b):
    global s
    assert s.count(a) == 1, a[:70]; s = s.replace(a, b)
rep('function postcardFront(businessName: string, brandColor = "#0B62D6", logoUrl = "", design = "bold") {',
    'function postcardFront(businessName: string, brandColor = "#0B62D6", logoUrl = "", design = "bold", photoUrl = "") {\n'
    '  if (design === "photo" && /^https:\\/\\//.test(photoUrl)) {\n'
    '    const lg = logoUrl ? `<img src="${escapeHtml(logoUrl)}" style="height:0.75in;width:0.75in;object-fit:contain;background:#fff;border-radius:6px;padding:4px;margin-right:0.18in"/>` : "";\n'
    '    return `<div style="position:relative;width:6.25in;height:4.25in;background:${brandColor} url(\'${escapeHtml(photoUrl)}\') center/cover;font-family:Helvetica,Arial,sans-serif;overflow:hidden">'
    '<div style="position:absolute;left:0;right:0;bottom:0;height:2.6in;background:linear-gradient(rgba(0,0,0,0),rgba(0,0,0,.66))"></div>'
    '<div style="position:absolute;left:0.4in;right:0.4in;bottom:0.35in;color:#fff;display:flex;align-items:flex-end">${lg}<div>'
    '<div style="font-family:Georgia,serif;font-size:30px;font-weight:bold;line-height:1.1">${escapeHtml(businessName)}</div>'
    '<div style="font-size:12px;letter-spacing:2px;text-transform:uppercase;margin-top:6px;opacity:.9">A little something, just for you</div></div></div></div>`;\n'
    '  }')
rep('async function sendPostcard(customer: Customer, businessName: string, message: string, whiteLabel: boolean, brandColor = "#0B62D6", logoUrl = "", design = "bold", idemKey = "") {',
    'async function sendPostcard(customer: Customer, businessName: string, message: string, whiteLabel: boolean, brandColor = "#0B62D6", logoUrl = "", design = "bold", idemKey = "", photoUrl = "") {')
rep('front: lobFrontTpl || postcardFront(businessName, brandColor, logoUrl, design),',
    'front: lobFrontTpl || postcardFront(businessName, brandColor, logoUrl, design, photoUrl),')
rep('String(campaign.postcard_design || "bold"), payKey);',
    'String(campaign.postcard_design || "bold"), payKey, String((campaign as Record<string, unknown>).postcard_photo_url || ""));')
open(p, "w").write(s); print("patched")
