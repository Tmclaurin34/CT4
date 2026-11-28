#!/usr/bin/env python3
"""Catalog look for the automatic welcome-back mailer (PREVIEW ONLY). Requires auto_mailer_patch.py first.

Owner asked for it to look like the Victoria's Secret mailer: full-bleed photos on every panel, elegant
high-contrast serif type, a four-photo "services" spread, and a dark stacked coupon strip with a date on
every offer. Everything is still automatic. Idempotent (MARK).
Usage: python3 site-patches/auto_mailer_catalog_patch.py <index.html>
"""
import sys

MARK = "/* ct-auto-mailer-catalog */"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)
if "/* ct-auto-mailer */" not in s:
    sys.exit("run auto_mailer_patch.py first")

def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"anchor found {n} times: {old[:80]}")
    s = s.replace(old, new)

# draw the catalog version
rep("'+ctamRender(CTAM.side)+'", "'+ctamRenderCat(CTAM.side)+'")

JS = r'''
''' + MARK + r'''
var CTAM_CAT={
 nails:{back:"Fresh sets<br>&amp; bright colors",backSub:"Featuring our newest looks.",gridT:"Treat yourself",gridSub:"Pretty nails and a little pampering make every week better.",usual:"Your usual: gel manicure, every 3 weeks."},
 salon:{back:"New season,<br>new look",backSub:"Featuring our newest styles.",gridT:"Made for you",gridSub:"A fresh look and an hour that's just for you.",usual:"Your usual: cut and style, every 6 weeks."},
 gym:{back:"Stronger<br>every day",backSub:"Everything you need, right where you left it.",gridT:"Your floor",gridSub:"Cardio, strength and space to train your way.",usual:"Your usual: 6 a.m., Mon, Wed and Fri."},
 cafe:{back:"Freshly made<br>&amp; worth the trip",backSub:"Featuring what's new on the counter.",gridT:"Your favorites",gridSub:"Made fresh every morning, just how you like it.",usual:"Your usual: oat milk latte and an almond croissant."},
 restaurant:{back:"Good food<br>&amp; better company",backSub:"Featuring what's new on the menu.",gridT:"Your table awaits",gridSub:"The dishes you love and a few new ones to try.",usual:"Your usual: Friday dinner for two."},
 retail:{back:"New things<br>to discover",backSub:"Featuring what just came in.",gridT:"Just in",gridSub:"New finds, picked out with you in mind.",usual:"Your usual: a Saturday browse."},
 auto:{back:"Ready for<br>the road",backSub:"Honest work, done right.",gridT:"What we do",gridSub:"Everything your car needs, under one roof.",usual:"Your usual: oil change, every 6 months."}
};
function ctamRenderCat(side){
 var sc=CTAM.scan||{},type=ctamType(),T=CTAM_T[type]||CTAM_T.retail,C=CTAM_CAT[type]||CTAM_CAT.retail;
 var own=(localStorage.getItem("ct_brand_color")||"");
 var p=(own&&own.toUpperCase()!=="#FFD166")?own:((sc.colors||[])[0]||"#1f2937");
 var d=ctamMix(p,"#000000",ctamLum(p)>.35?.62:.45);
 var name=ctamEsc((bizLock&&bizLock.business_name)||sc.business_name||"Your business");
 var host=ctamEsc(String(CTAM.site||"").replace(/^https?:\/\/(www\.)?/,""));
 var ps=ctamPhotos(),k=CTAM.coverIdx||0;
 function ph(n){if(n>=ps.length)return null;return ps[(k+n)%ps.length];} // never repeat a photo: extra panels use brand color
 function bg(n,extra){var q=ph(n);return q?'style="'+ctamPhotoCss(q)+(extra||"")+'"':'style="background:linear-gradient(160deg,'+p+','+d+')'+(extra||"")+'"';}
 var mo=new Date().getMonth(),holiday=(mo===10||mo===11);
 var exp="Now – Jan. 4, 2027";
 var svc=(sc.services||[]).filter(function(x){return x&&x.name;}),newName=svc[0]?ctamEsc(svc[0].name):"Our newest look";
 var cap=svc.length?svc.slice(0,6).map(function(x){return ctamEsc(x.name)+(x.price?", "+ctamEsc(x.price):"");}).join(". ")+".":(sc.facts||[]).slice(0,4).map(ctamEsc).join(". ")+".";
 var logoU=(typeof brandLogoUrl!=="undefined"&&brandLogoUrl)||(bizLock&&bizLock.logo_url)||(sc.logo&&(sc.logo.enhanced||sc.logo.url))||"";
 var vars="--p:"+p+";--d:"+d+";";
 if(side==="outside")return '<div class="m vs" style="'+vars+'">'
  +'<div class="pn vsfull" '+bg(1)+'><div class="vsshade"></div><div class="vsbot"><div class="vsh">'+C.back+'</div><div class="vssub">'+C.backSub+'</div></div><div class="smp" style="color:#fff">Sample · made automatically by Clicktide</div></div>'
  +'<div class="pn vsaddr" '+bg(2)+'><div class="vstint"></div><div class="vsnew"><div class="vseb">'+(svc.length?"New":"Inside, just for you")+'</div><div class="vsserif">'+(svc.length?newName:T.you.replace(/<[^>]+>/g," ").replace(/\s+/g," "))+'</div><div class="vsital">'+ctamEsc((function(t){t=String(t||"Made just for you");if(t.length<=64)return t;t=t.slice(0,64);return t.slice(0,t.lastIndexOf(" ")).replace(/[,;:\-–]+$/,"")+"…";})(sc.tagline))+'</div></div>'
  +'<div class="vslabel"><div class="vsind">PRESORTED STD<br>US POSTAGE PAID</div><div class="vsto">Alex Sample<br>100 Example Ave<br>Hometown, NY 10000</div><div class="vsqrline"><span class="qrb s"></span><span>Scan for your offers.<br>Rather not get mail? Tell us in person.</span></div></div>'
  +'<div class="smp" style="color:#fff">Sample address</div></div>'
  +'<div class="pn vsfull" '+bg(0)+'><div class="vsshade top"></div><div class="vsshade"></div><div class="vsbrand">'+(logoU?'<img src="'+ctamEsc(logoU)+'" alt="">':"")+'<span>'+name+'</span></div>'
  +'<div class="vsbot center"><div class="vsh big">'+(holiday?"It's the season<br>to shine":"We saved<br>your favorites")+'</div><div class="vscaps">Alex, exclusive offers inside</div></div><div class="smp" style="color:#fff">Sample'+(ps.length&&host?' · photo from '+host:"")+'</div></div>'
  +'</div>';
 return '<div class="m vs" style="'+vars+'">'
  +(ph(3)?'<div class="pn vsfull" '+bg(3)+'><div class="vsshade"></div><div class="vscap">'+C.usual+' <i>Sample customer.</i></div></div>'
   :'<div class="pn vsfull" '+bg(3)+'><div class="vsnew"><div class="vseb">Your '+name+'</div><div class="vsserif">'+T.you.replace(/<[^>]+>/g," ").replace(/\s+/g," ")+'</div><div class="vsstats">'+T.stats.map(function(x){return '<div><span>'+x[0]+'</span>'+x[1]+'</div>';}).join("")+'</div><div class="vsital" style="font-size:24px;margin-top:26px">'+T.last+'</div></div><div class="smp" style="color:#fff">Sample customer data</div></div>')
  +(ps.length>=4?'<div class="pn vsgrid"><div class="vsg">'+[4,5,6,7,0,1,2].filter(function(n){return n<ps.length;}).slice(0,4).map(function(n){return '<div class="vst" '+bg(n)+'></div>';}).join("")+'</div>'
  +'<div class="vsgt">'+C.gridT+'</div><div class="vsgs">'+C.gridSub+'</div><div class="vsfine">'+cap+'</div></div>'
  :'<div class="pn vsgrid vslist"><div class="vsgt" style="margin-top:40px">'+C.gridT+'</div><div class="vsgs">'+C.gridSub+'</div><div class="vsul">'+svc.slice(0,6).map(function(x){return ctamEsc(x.name)+(x.price?' <b>'+ctamEsc(x.price)+'</b>':"");}).concat((sc.facts||[]).map(ctamEsc)).slice(0,6).map(function(t){return '<div>'+t+'</div>';}).join("")+'</div></div>')
  +'<div class="pn vscoup">'+T.offers.map(function(o,i){return (i?'<div class="vsdiv"></div>':"")+'<div class="vsc"><div class="vsdate">'+exp+'</div><div class="vsbig">'+ctamEsc(o[0])+'</div><div class="vsw">'+ctamEsc(o[1])+'</div><div class="vsnm">'+name+'</div></div>';}).join("")
  +'<div class="vscode"><span class="qrb s"></span><span>Show this or scan at the counter<br>Code <b>CT-8R2T</b> · one use per offer</span></div><div class="smp" style="color:#fff">Sample offers</div></div>'
  +'</div>';
}
'''
rep('function ctAutoMailerSlot(){', JS + '\nfunction ctAutoMailerSlot(){')

CSS = r'''<style id="ct-auto-mailer-catalog">
@import url("https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;0,500;0,600;1,400;1,500&display=swap");
.ctam .m.vs{font-family:Inter,Arial,sans-serif}
.ctam .vs .pn{padding:0;background-color:#ddd;background-size:cover;background-position:center}
.ctam .vs .vsfull{color:#fff}
.ctam .vs .vsshade{position:absolute;left:0;right:0;bottom:0;height:62%;background:linear-gradient(transparent,rgba(0,0,0,.62))}
.ctam .vs .vsshade.top{top:0;bottom:auto;height:30%;background:linear-gradient(rgba(0,0,0,.45),transparent)}
.ctam .vs .vsbot{position:absolute;left:46px;right:46px;bottom:70px}
.ctam .vs .vsbot.center{text-align:center}
.ctam .vs .vsh{font-family:"Playfair Display",Georgia,serif;font-weight:400;font-size:50px;line-height:1.04;letter-spacing:.02em;text-transform:uppercase}
.ctam .vs .vsh.big{font-size:56px}
.ctam .vs .vssub{font-size:17px;margin-top:12px;opacity:.95}
.ctam .vs .vscaps{font-size:15px;font-weight:700;letter-spacing:.22em;text-transform:uppercase;margin-top:16px}
.ctam .vs .vsbrand{position:absolute;top:40px;left:0;right:0;text-align:center;font-family:"Playfair Display",Georgia,serif;font-size:34px;letter-spacing:.14em;text-transform:uppercase;display:flex;flex-direction:column;align-items:center;gap:10px}
.ctam .vs .vsbrand img{height:64px;width:64px;object-fit:contain;border-radius:8px;background:#fff;padding:4px}
.ctam .vs .vsaddr{color:#fff}
.ctam .vs .vstint{position:absolute;inset:0;background:linear-gradient(170deg,color-mix(in srgb,var(--p) 55%,transparent),color-mix(in srgb,var(--d) 85%,transparent))}
.ctam .vs .vsnew{position:absolute;left:46px;right:46px;top:64px}
.ctam .vs .vseb{font-size:15px;font-weight:800;letter-spacing:.24em;text-transform:uppercase}
.ctam .vs .vsserif{font-family:"Playfair Display",Georgia,serif;font-size:50px;line-height:1.04;text-transform:uppercase;letter-spacing:.03em;margin-top:10px}
.ctam .vs .vsital{font-family:"Playfair Display",Georgia,serif;font-style:italic;font-size:28px;margin-top:12px;opacity:.95}
.ctam .vs .vslabel{position:absolute;left:46px;right:46px;bottom:56px;background:#fff;color:#111;border-radius:4px;padding:22px 24px}
.ctam .vs .vsind{position:absolute;top:14px;right:14px;border:1px solid #111;font-size:9px;font-weight:800;line-height:1.3;padding:5px 7px;text-align:center}
.ctam .vs .vsto{font-family:"Courier New",monospace;font-size:18px;line-height:1.45;margin-top:18px}
.ctam .vs .vsqrline{display:flex;gap:12px;align-items:center;margin-top:16px;font-size:11px;line-height:1.35;color:#333}
.ctam .vs .qrb.s{width:54px;height:54px;flex:none;background:repeating-conic-gradient(#111 0 25%,#fff 0 50%) 0 0/11px 11px;outline:2px solid #111;border:3px solid #fff}
.ctam .vs .vscap{position:absolute;left:40px;right:40px;bottom:34px;font-size:13px;line-height:1.45}
.ctam .vs .vsgrid{background:#fff;padding:46px 40px}
.ctam .vs .vsg{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.ctam .vs .vst{height:250px;background-color:#eee;background-size:cover;background-position:center}
.ctam .vs .vsgt{font-family:"Playfair Display",Georgia,serif;font-style:italic;font-size:46px;text-transform:uppercase;letter-spacing:.02em;text-align:center;margin-top:30px;line-height:1.05}
.ctam .vs .vsgs{text-align:center;font-size:16px;margin-top:10px;color:#333}
.ctam .vs .vsstats{margin-top:34px;border-top:1px solid rgba(255,255,255,.4)}
.ctam .vs .vsstats div{display:flex;align-items:baseline;gap:18px;padding:16px 0;border-bottom:1px solid rgba(255,255,255,.25);font-size:18px}
.ctam .vs .vsstats span{font-family:"Playfair Display",Georgia,serif;font-size:40px;min-width:120px}
.ctam .vs .vsul{margin-top:34px;border-top:1px solid #111}
.ctam .vs .vsul div{font-family:"Playfair Display",Georgia,serif;font-size:26px;text-transform:uppercase;letter-spacing:.04em;text-align:center;padding:16px 0;border-bottom:1px solid #ddd}
.ctam .vs .vsul b{font-family:Inter,Arial,sans-serif;font-size:18px;color:var(--p);margin-left:8px}
.ctam .vs .vsfine{font-size:11px;line-height:1.5;color:#444;margin-top:22px;text-align:center}
.ctam .vs .vscoup{background:var(--d);color:#fff;padding:40px 54px;text-align:center;display:flex;flex-direction:column;justify-content:center}
.ctam .vs .vsc{padding:6px 0}
.ctam .vs .vsdate{font-size:13px;letter-spacing:.14em;text-transform:uppercase}
.ctam .vs .vsbig{font-family:"Playfair Display",Georgia,serif;font-size:54px;line-height:1;text-transform:uppercase;margin-top:8px}
.ctam .vs .vsw{font-size:14px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;margin-top:8px}
.ctam .vs .vsnm{font-family:"Playfair Display",Georgia,serif;font-size:20px;text-transform:uppercase;letter-spacing:.08em;margin-top:12px}
.ctam .vs .vsdiv{height:1px;background:rgba(255,255,255,.35);margin:18px 30px}
.ctam .vs .vscode{display:flex;gap:12px;align-items:center;justify-content:center;margin-top:24px;font-size:11.5px;line-height:1.4;text-align:left}
</style>
</head>'''
rep('</head>', CSS)
open(path, "w", encoding="utf-8").write(s)
print("patched")
