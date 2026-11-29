#!/usr/bin/env python3
"""Website AND Instagram together for the automatic mailer (PREVIEW, 2026-11-29).
Needs instagram_connect_patch.py + instagram_icon_patch.py.

Owner: "can they add both". Before: one source at a time (a website always won and Instagram photos
were ignored). Now:
- Business details (name, logo, hours, address, phone, services) still come from the website.
- Photos are pooled from the website AND the connected Instagram; the usual picker (skips stock,
  close-up faces, text graphics; best cover score first) chooses the cover from both.
- "Made from yourbusiness.com + Instagram @handle"; a cover photo from Instagram is labelled @handle.
- With a website, the card always offers "Add your Instagram photos" (or Refresh / Disconnect once added).
- Adding Instagram photos asks for a fresh "Looks good" approval (different photos = new design).
- Sharpening works per photo source (each photo remembers its own scan key and index).
- The cached website scan stays website-only; Instagram is re-read on each load, so a disconnect
  takes the photos straight out.
- Disconnect with a website keeps the website mailer; without one it goes back to the empty card.
Demo mode: unchanged (nothing is connected in the demo).
Idempotent (MARK). Usage: python3 site-patches/instagram_both_patch.py <index.html>
"""
import sys

MARK = "/*ct-ig-both*/"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)
for need in ("/* ct-instagram */", "ct-ig-glyph"):
    if need not in s:
        sys.exit("missing prerequisite: " + need)


def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"anchor found {n} times: {old[:90]}")
    s = s.replace(old, new)


GLYPH_START = '<svg class="ct-ig-glyph"'

# 1) Helpers, placed before ctamIgOffer.
rep("function ctamIgOffer(){", MARK + r'''
// Read the connected Instagram (photos + username) without changing which source the card uses.
async function ctamIgFetch(){
 try{
  var tok=(typeof S!=="undefined"&&S&&S.token)||"";
  if(!tok||(typeof DEMO!=="undefined"&&DEMO))return null;
  var r=await fetch(FN+"/instagram-connect",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+tok},body:JSON.stringify({action:"status"})});
  var d=await r.json().catch(function(){return {};});
  return (d&&d.connected&&d.scan)?{username:String(d.username||"").replace(/[^A-Za-z0-9._]/g,""),scan:d.scan}:null;
 }catch(e){return null;}
}
// Website scan + Instagram photos -> one scan. Website details win; photos are pooled.
async function ctamMergeIg(){
 var web=CTAM.scan;
 if(!web||web.source==="instagram"||web.ig_merged)return;
 var ig=await ctamIgFetch();if(!ig)return;
 var wk=web.url_key||"",ik=ig.scan.url_key||"";
 var photos=(web.photos||[]).map(function(p,i){return Object.assign({},p,{src_key:wk,src_i:i});})
  .concat((ig.scan.photos||[]).map(function(p,i){return Object.assign({},p,{src_key:ik,src_i:i,source:"instagram"});}));
 CTAM.scan=Object.assign({},web,{photos:photos,usable_photos:(Number(web.usable_photos)||0)+(Number(ig.scan.usable_photos)||0),
  logo:web.logo||ig.scan.logo,ig_merged:true,ig_user:ig.username});
}
// The website-only version of the current scan (what gets cached).
function ctamWebOnly(sc){
 if(!sc||!sc.ig_merged)return sc;
 var wk=sc.url_key||"";
 return Object.assign({},sc,{photos:(sc.photos||[]).filter(function(p){return p.src_key===wk;}).map(function(p){var q=Object.assign({},p);delete q.src_key;delete q.src_i;return q;}),ig_merged:false,ig_user:""});
}
function ctamOkKey(){return "ct_am_ok_"+CTAM.site+(CTAM.scan&&CTAM.scan.ig_merged?"+ig":"");}
function ctamMadeFrom(){
 var site=ctamEsc(String(CTAM.site||"").replace(/^https?:\/\/(www\.)?/,""));
 return (CTAM.scan&&CTAM.scan.ig_merged&&CTAM.scan.ig_user)?site+" + Instagram @"+ctamEsc(CTAM.scan.ig_user):site;
}
function ctamIgOffer(){''')

# 2) Offer: connected-via-merge counts as connected; with a website the invite says "Add your Instagram photos".
rep('if(CTAM.scan&&CTAM.scan.source==="instagram")return',
    'if(CTAM.scan&&(CTAM.scan.source==="instagram"||CTAM.scan.ig_merged))return')
rep('''return '<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:10px"><span style="font-size:12.5px;color:#0F1115">Photos on Instagram instead?</span>\'''',
    '''var withSite=!!(CTAM.site&&CTAM.scan&&CTAM.scan.source!=="instagram");
 return '<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:10px"><span style="font-size:12.5px;color:#0F1115">'+(withSite?'Better photos on Instagram?':'Photos on Instagram instead?')+'</span>\'''')
rep('''stroke="none"/></svg>Connect Instagram</button></div>';''',
    '''stroke="none"/></svg>'+(withSite?'Add your Instagram photos':'Connect Instagram')+'</button></div>';''')

# 3) Load: merge after the website scan is in hand.
rep('ctamDraw();\n ctamAutoSharpen();\n}', 'await ctamMergeIg();\n ctamDraw();\n ctamAutoSharpen();\n}')

# 4) Draw: approval per photo set, "Made from" line, invite shown when the mailer has photos too.
rep('var ok=localStorage.getItem("ct_am_ok_"+CTAM.site);', 'var ok=localStorage.getItem(ctamOkKey());')
rep('''Made from '+ctamEsc(CTAM.site.replace(/^https?:\\/\\/(www\\.)?/,""))+'. The customer''',
    '''Made from '+ctamMadeFrom()+'. The customer''')
rep("+(ok?'<div style=\"margin-top:10px;font-size:13px;color:#15803D",
    "+(ps.length?ctamIgOffer():\"\")+(ok?'<div style=\"margin-top:10px;font-size:13px;color:#15803D")
rep('function ctamApprove(){try{localStorage.setItem("ct_am_ok_"+CTAM.site,new Date().toISOString());}catch(e){}ctamDraw();}',
    'function ctamApprove(){try{localStorage.setItem(ctamOkKey(),new Date().toISOString());}catch(e){}ctamDraw();}')

rep('''(CTAM.scan&&CTAM.scan.source==="instagram"?"Instagram":"website")''',
    '''(CTAM.scan&&CTAM.scan.source==="instagram"?"Instagram":(CTAM.scan&&CTAM.scan.ig_merged?"website or Instagram":"website"))''')

# 5) Cover label names the Instagram account when the cover photo came from there.
rep("(pick.cover&&host?' · photo from '+host:\"\")",
    "(pick.cover&&host?' · photo from '+(pick.cover.source===\"instagram\"&&sc.ig_user?'@'+ctamEsc(sc.ig_user):host):\"\")")

rep("""(ps.length&&host?' · photo from '+host:"")""",
    """(ps.length&&host?' · photos from '+(CTAM.scan&&CTAM.scan.ig_merged&&CTAM.scan.ig_user?host+' & @'+ctamEsc(CTAM.scan.ig_user):host):"")""")

# 6) Sharpen each photo against its own scan; cache only the website part.
rep('body:JSON.stringify({url_key:CTAM.scan.url_key,photo:p.i})',
    'body:JSON.stringify({url_key:p.src_key||CTAM.scan.url_key,photo:(p.src_i!=null?p.src_i:p.i)})')
rep('if(changed){try{localStorage.setItem("ct_am_scan_"+CTAM.site,JSON.stringify({t:Date.now(),d:CTAM.scan}));}catch(e){}ctamDraw();}',
    'if(changed){try{if(CTAM.scan.source!=="instagram")localStorage.setItem("ct_am_scan_"+CTAM.site,JSON.stringify({t:Date.now(),d:ctamWebOnly(CTAM.scan)}));}catch(e){}ctamDraw();}')

# 7) Disconnect: keep the website mailer if there is a website.
rep('  CTAM.scan=null;CTAM.site="";ctamDraw();ctToast("Instagram disconnected.',
    '  var hadSite=!!(typeof bizLock!=="undefined"&&bizLock&&bizLock.website);CTAM.scan=null;CTAM.site="";if(hadSite)ctAutoMailerLoad();else ctamDraw();ctToast("Instagram disconnected.')

open(path, "w", encoding="utf-8").write(s)
print("patched")
