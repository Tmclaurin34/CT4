#!/usr/bin/env python3
"""Change / remove the website on the mailer card, saved for real (PREVIEW, 2026-11-29).
Needs auto_mailer + instagram_connect + instagram_both + mailer_loading_spinner patches.

Owner: "how can they disconnect their website, what if they put the wrong website by accident".
Found: on a trial or paid account the website typed on the card was NOT saved (the database's
verified-profile guard refuses website changes that skip the 6-digit code; the card ignored the
error), so it was gone after a refresh. Now:
1. Typing a website first shows the designed mailer with "Is this your business? <name> · <site>"
   [Yes, that's us] [No, change it]. The "Looks good" approval waits for that answer.
2. "Yes" saves the website: directly where the database allows it (sign-up before checkout),
   otherwise through the same 6-digit code confirmation as Settings (confirm-biz-change), so the
   anti-hijack protection stays. Nothing about the protection changes.
3. Under the mailer: "Wrong website? Change it" (box comes back, filled in) and "Remove website"
   (confirm, then saved the same way; with Instagram connected the mailer keeps going from Instagram,
   otherwise the card goes back to empty).
4. "We couldn't read your website" now offers "Change website" next to "Try again".
Demo: the same screens, nothing is saved.
Idempotent (MARK). Usage: python3 site-patches/website_manage_patch.py <index.html>
"""
import sys

MARK = "/*ct-site-manage*/"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)
for need in ("/*ct-ig-both*/", "ct-am-spin"):
    if need not in s:
        sys.exit("missing prerequisite: " + need)


def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"anchor found {n} times: {old[:90]}")
    s = s.replace(old, new)


# 1) Typing a website: design first, save only after "Yes, that's us".
rep(''' CTAM.err="";
 if(!DEMO&&typeof setBizFields==="function"){try{await setBizFields({website:v});}catch(e){}}
 if(bizLock)bizLock.website=v;
 CTAM.site=v;CTAM.scan=null;ctAutoMailerLoad();
}''', ''' CTAM.err="";CTAM.editing=false;
 CTAM.unconfirmed=v;CTAM.site=v;CTAM.scan=null;ctAutoMailerLoad();
}
''' + MARK + r'''
function ctamSavedSite(){return ctWebNorm((typeof bizLock!=="undefined"&&bizLock&&bizLock.website)||"");}
// Save the website (or "" to remove it). Returns "saved" | "code" (a 6-digit code was sent; the
// change applies after the owner enters it) | "error".
async function ctamPersistSite(v){
 if(typeof DEMO!=="undefined"&&DEMO){if(bizLock)bizLock.website=v;return "saved";}
 try{
  if(typeof setBizFields==="function"&&await setBizFields({website:v})){
   var b=(typeof loadBiz==="function")?await loadBiz():null;
   if(b&&ctWebNorm(b.website||"")===ctWebNorm(v)){if(bizLock)bizLock.website=v;return "saved";}
  }
 }catch(e){}
 if(typeof bizChangeRequest!=="function")return "error";
 window.__bcFields={website:v};
 await bizChangeRequest("email");
 return document.getElementById("bcCode")?"code":"error";
}
async function ctamConfirmSite(btn){
 var v=CTAM.unconfirmed;if(!v)return;
 if(btn){btn.disabled=true;btn.textContent="Saving…";}
 var r=await ctamPersistSite(v);
 if(r==="saved"){CTAM.unconfirmed=null;ctamDraw();if(typeof ctToast==="function")ctToast("Website saved.","success");return;}
 if(btn){btn.disabled=false;btn.textContent="Yes, that's us";}
 if(r==="code"){if(typeof ctToast==="function")ctToast("Enter the 6-digit code we sent you to save your website.","info");return;}
 if(typeof ctToast==="function")ctToast("Couldn't save your website right now. Please try again.","error");
}
function ctamChangeSite(){CTAM.editing=true;CTAM.err="";ctamDraw();var i=document.getElementById("ctamWeb");if(i){i.focus();i.select();}}
function ctamCancelEdit(){CTAM.editing=false;CTAM.err="";ctamDraw();}
async function ctamRemoveSite(){
 var hasIg=!!(CTAM.scan&&CTAM.scan.ig_merged);
 if(typeof confirmModal==="function"&&!(await confirmModal({title:"Remove your website?",message:hasIg?"Your mailer will be made from your Instagram photos only. You can add a website again any time.":"Your mailer will be cleared. You can add a website again any time.",okText:"Remove",cancelText:"Keep it"})))return;
 if(CTAM.unconfirmed&&!ctamSavedSite()){CTAM.unconfirmed=null;CTAM.site="";CTAM.scan=null;ctAutoMailerLoad();return;}
 var r=await ctamPersistSite("");
 if(r==="saved"){try{localStorage.removeItem("ct_am_scan_"+CTAM.site);}catch(e){}CTAM.unconfirmed=null;CTAM.site="";CTAM.scan=null;ctAutoMailerLoad();if(typeof ctToast==="function")ctToast("Website removed.","success");return;}
 if(r==="code"){if(typeof ctToast==="function")ctToast("Enter the 6-digit code we sent you to remove your website.","info");return;}
 if(typeof ctToast==="function")ctToast("Couldn't remove your website right now. Please try again.","error");
}
function ctamSiteLinks(){
 if(!CTAM.site||(CTAM.scan&&CTAM.scan.source==="instagram"))return "";
 return '<div style="font-size:12.5px;color:#0F1115;margin-top:8px"><a href="#" onclick="ctamChangeSite();return false" style="color:#0F1115">Wrong website? Change it</a> · <a href="#" onclick="ctamRemoveSite();return false" style="color:#0F1115">Remove website</a></div>';
}
function ctamConfirmBox(){
 if(!CTAM.unconfirmed||!CTAM.scan)return "";
 var nm=ctamEsc(CTAM.scan.business_name||"this business"),host=ctamEsc(String(CTAM.site||"").replace(/^https?:\/\/(www\.)?/,"").replace(/\/$/,""));
 return '<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;background:#F6F7F9;border-radius:12px;padding:12px 14px;margin:0 0 12px">'
  +'<div style="flex:1;min-width:200px;font-size:13.5px;color:#0F1115">Is this your business? <b>'+nm+'</b> · '+host+'</div>'
  +'<button class="btn btn-gold" style="padding:8px 14px;font-size:13px" onclick="ctamConfirmSite(this)">Yes, that\'s us</button>'
  +'<button class="btn btn-ghost" style="padding:8px 14px;font-size:13px" onclick="ctamChangeSite()">No, change it</button></div>';
}''')

# 2) Which site to show: one being checked first, then the saved one.
rep('async function ctAutoMailerLoad(){\n var site=ctWebNorm((typeof bizLock!=="undefined"&&bizLock&&bizLock.website)||CTAM.site||"");',
    'async function ctAutoMailerLoad(){\n var site=ctWebNorm(CTAM.unconfirmed||(typeof bizLock!=="undefined"&&bizLock&&bizLock.website)||CTAM.site||"");\n if(CTAM.unconfirmed&&ctWebNorm(CTAM.unconfirmed)===ctamSavedSite())CTAM.unconfirmed=null; // saved (e.g. after the code)')

# 3) Draw: the edit box, the "is this you" box, the links, approval waits for the answer.
rep("if(!CTAM.site){\n  el.innerHTML=ctamCard(",
    "if(CTAM.editing&&CTAM.site){\n  el.innerHTML=ctamCard(head+'</div><p style=\"font-size:13.5px;color:#0F1115;margin:0 0 10px\">Enter the right website and we\\'ll design your mailer again.</p><div style=\"display:flex;gap:8px;flex-wrap:wrap\"><input class=\"fi\" id=\"ctamWeb\" value=\"'+ctamEsc(String(CTAM.site).replace(/^https?:\\/\\/(www\\.)?/,\"\").replace(/\\/$/,\"\"))+'\" style=\"flex:1;min-width:200px;margin:0\"/><button class=\"btn btn-gold\" onclick=\"ctamSaveSite()\">Design my mailer</button><button class=\"btn btn-ghost\" onclick=\"ctamCancelEdit()\">Cancel</button></div>'+(CTAM.err?'<div style=\"color:#B42318;font-size:13px;margin-top:8px\">'+ctamEsc(CTAM.err)+'</div>':\"\"));\n  return;}\n if(!CTAM.site){\n  el.innerHTML=ctamCard(")
rep("""</p><button class="btn btn-ghost" onclick="ctamRetry()">Try again</button>');return;}""",
    """</p><div style="display:flex;gap:8px;flex-wrap:wrap"><button class="btn btn-ghost" onclick="ctamRetry()">Try again</button><button class="btn btn-ghost" onclick="ctamChangeSite()">Change website</button></div>');return;}""")
rep("""+'<div class="ctam-stage" id="ctamStage">""", """+ctamConfirmBox()+'<div class="ctam-stage" id="ctamStage">""")
rep("""+(ps.length?ctamIgOffer():"")+(ok?""", """+(ps.length?ctamIgOffer():"")+ctamSiteLinks()+(ok?""")
rep("""(ps.length?'<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:12px"><button class="btn btn-gold" onclick="ctamApprove()">""",
    """(CTAM.unconfirmed?'':ps.length?'<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:12px"><button class="btn btn-gold" onclick="ctamApprove()">""")

open(path, "w", encoding="utf-8").write(s)
print("patched")
