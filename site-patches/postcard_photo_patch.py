#!/usr/bin/env python3
"""Website photo on the regular 4x6 postcard (PREVIEW ONLY). Requires auto_mailer_patch.py first.

Adds a "Photo" postcard design: the business's best website photo full-bleed, with its logo and name.
Chosen automatically for new postcard campaigns when a photo is available (owner can still pick another).
The print engine (campaign-runner postcardFront) change is STAGED in
outputs/after-shopify-approval/postcard-photo/ and not deployed. Until then the live runner prints an unknown
design as the Modern one, so saving "photo" is safe.
Idempotent (MARK). Usage: python3 site-patches/postcard_photo_patch.py <index.html>
"""
import sys

MARK = "/* ct-postcard-photo */"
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

# 1) photo front
rep('function pcFront(design,color,logo,biz){\n  biz=biz||"Your business";',
    'function pcFront(design,color,logo,biz){\n  biz=biz||"Your business";\n'
    '  if(design==="photo"){var _ph=ctamPostcardPhoto();if(_ph)return ctPcPhotoFront(_ph,color,logo,biz);design="bold";}')
# 2) swatch look
rep('function pcSwatch(did,dl,color,sel){\n  color=color||"#0B62D6";\n  var box=did==="bold"?"background:"+color',
    'function pcSwatch(did,dl,color,sel){\n  color=color||"#0B62D6";\n  var box=did==="photo"?"background:"+color+" "+ctamUrl(ctamPostcardPhoto()||"")+" center/cover":did==="bold"?"background:"+color')
# 3) design list: Photo first (only when a photo exists) + auto-pick it for new postcards
rep('<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:8px">${[["bold","Modern"],["minimal","Elegant"],["banner","Editorial"],["framed","Classic"]].map(',
    '<div style="display:grid;grid-template-columns:repeat(${ctamPostcardPhoto()?5:4},1fr);gap:8px">${(ctPcAutoPhoto(),[["photo","Photo"],["bold","Modern"],["minimal","Elegant"],["banner","Editorial"],["framed","Classic"]].filter(function(d){return d[0]!=="photo"||!!ctamPostcardPhoto();})).map(')
rep('function setPcDesign(d){cmPcDesign=d;', 'function setPcDesign(d){cmPcTouched=true;cmPcDesign=d;')
rep('cmPcDesign="bold";cmAiOpts=[];', 'cmPcDesign="bold";cmPcTouched=false;cmAiOpts=[];')

JS = r'''
''' + MARK + r'''
var cmPcTouched=false;
// Best website photo for a 4x6 postcard front: the owner's approved mailer photos, landscape first.
function ctamPostcardPhoto(){
 try{
  var site=ctWebNorm((typeof bizLock!=="undefined"&&bizLock&&bizLock.website)||CTAM.site||"");
  if(!site)return "";
  var sc=CTAM.scan;
  if(!sc){var c=JSON.parse(localStorage.getItem("ct_am_scan_"+site)||"null");sc=c&&c.d;}
  if(!sc)return "";
  var ps=(sc.photos||[]).filter(ctamUsable).sort(function(a,b){
   var sa=(a.cover_score||0)-(a.maybe_stock?4:0)-(a.unchecked?8:0)+(a.w>=a.h?2:0),sb=(b.cover_score||0)-(b.maybe_stock?4:0)-(b.unchecked?8:0)+(b.w>=b.h?2:0);return sb-sa;});
  return ps[0]?(ps[0].enhanced||ps[0].url):"";
 }catch(e){return "";}
}
function ctPcAutoPhoto(){if(!cmPcTouched&&!cmEditId&&cmPcDesign==="bold"&&ctamPostcardPhoto())cmPcDesign="photo";return "";}
function ctPcPhotoFront(ph,color,logo,biz){
 if(!logo){try{var _sc=CTAM.scan||(JSON.parse(localStorage.getItem("ct_am_scan_"+ctWebNorm((bizLock&&bizLock.website)||CTAM.site||""))||"null")||{}).d;logo=(_sc&&_sc.logo&&(_sc.logo.enhanced||_sc.logo.url))||"";}catch(e){}}
 return '<div style="position:relative;width:100%;height:100%;background:'+color+' '+ctamUrl(ph)+' center/cover;font-family:Helvetica,Arial,sans-serif;overflow:hidden">'
  +'<div style="position:absolute;left:0;right:0;bottom:0;height:62%;background:linear-gradient(transparent,rgba(0,0,0,.66))"></div>'
  +'<div style="position:absolute;left:12px;right:12px;bottom:11px;color:#fff;display:flex;align-items:flex-end;gap:9px">'
  +(logo?'<img src="'+giftEsc(logo)+'" style="height:30px;width:30px;object-fit:contain;background:#fff;border-radius:5px;padding:2px;flex:none"/>':'')
  +'<div><div style="font-family:Georgia,\'Times New Roman\',serif;font-size:16px;font-weight:700;line-height:1.1;letter-spacing:.3px">'+giftEsc(biz)+'</div>'
  +'<div style="font-size:7.5px;letter-spacing:1.5px;text-transform:uppercase;opacity:.9;margin-top:4px">A little something, just for you</div></div></div></div>';
}
'''
rep('function ctAutoMailerSlot(){', JS + '\nfunction ctAutoMailerSlot(){')
open(path, "w", encoding="utf-8").write(s)
print("patched")
