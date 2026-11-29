#!/usr/bin/env python3
"""Loading spinner while the mailer is being designed (PREVIEW, 2026-11-29).
Owner: "put a loading symbol where it says 20 sec loading". The "Designing your mailer from …
this takes about 20 seconds" line gets a spinning ring in front of it (uses the existing
@keyframes spin) and a thin bar that slowly fills over ~25 seconds, so the wait reads as working.
Respects reduced-motion. Idempotent (MARK). Usage: python3 site-patches/mailer_loading_spinner_patch.py <index.html>
"""
import sys

MARK = "ct-am-spin"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)

old = """if(CTAM.busy&&!CTAM.scan){el.innerHTML=ctamCard(head+'</div><p style="font-size:13.5px;color:#0F1115;margin:0">Designing your mailer from '+ctamEsc(CTAM.site.replace(/^https?:\\/\\/(www\\.)?/,""))+'… this takes about 20 seconds.</p>');return;}"""
new = """if(CTAM.busy&&!CTAM.scan){el.innerHTML=ctamCard(head+'</div><div class=\"""" + MARK + """\" style="display:flex;align-items:center;gap:12px">'
  +'<span role="status" aria-label="Designing your mailer" style="flex:none;width:22px;height:22px;border-radius:50%;border:3px solid #E7E8EB;border-top-color:#E35B1F;animation:spin .8s linear infinite"></span>'
  +'<p style="font-size:13.5px;color:#0F1115;margin:0">Designing your mailer from '+ctamEsc(CTAM.site.replace(/^https?:\\/\\/(www\\.)?/,""))+'… this takes about 20 seconds.</p></div>'
  +'<div style="height:4px;border-radius:99px;background:#F1F2F4;margin-top:12px;overflow:hidden"><div class="ct-am-bar" style="height:100%;width:6%;background:#E35B1F;border-radius:99px;transition:width 25s cubic-bezier(.2,.6,.3,1)"></div></div>');
  setTimeout(function(){var b=el.querySelector(".ct-am-bar");if(b)b.style.width="92%";},50);return;}"""
if s.count(old) != 1:
    sys.exit(f"anchor found {s.count(old)} times")
s = s.replace(old, new)
css = "@media (prefers-reduced-motion:reduce){." + MARK + " span{animation:none!important}.ct-am-bar{transition:none!important}}"
if s.count("</style>") < 1:
    sys.exit("no style block")
s = s.replace("</style>", css + "</style>", 1)
open(path, "w", encoding="utf-8").write(s)
print("patched")
