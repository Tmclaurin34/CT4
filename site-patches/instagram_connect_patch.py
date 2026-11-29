#!/usr/bin/env python3
"""Connect Instagram on the welcome-back mailer card (PREVIEW ONLY). Requires auto_mailer_patch.py first.

- No website: the card offers "Connect Instagram" next to the website box.
- An Instagram/Facebook link typed into the website box points the owner to Connect Instagram instead.
- After Meta sends the owner back (?ig=connected|...), the card loads the copied photos from
  instagram-connect {action:"status"} and designs the mailer from them, the same way as a website.
- Demo mode only explains the step (nothing is connected).
Idempotent (MARK). Usage: python3 site-patches/instagram_connect_patch.py <index.html>
"""
import sys

MARK = "/* ct-instagram */"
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

# 1) no-website state: add Connect Instagram
rep('''onclick="ctamSaveSite()">Design my mailer</button></div>'+(CTAM.err?''',
    '''onclick="ctamSaveSite()">Design my mailer</button></div>'+ctamIgOffer()+(CTAM.err?''')
# 2) an Instagram/Facebook link typed as the website
rep(''' if(!v){CTAM.err="Enter your website address, like yourbusiness.com.";ctamDraw();return;}''',
    ''' if(!v){CTAM.err="Enter your website address, like yourbusiness.com.";ctamDraw();return;}
 if(/(^|\\.)(instagram\\.com|facebook\\.com|fb\\.com)$/i.test(String(v).replace(/^https?:\\/\\//,"").split("/")[0])){CTAM.err="That's a social media link. Tap Connect Instagram instead and we'll use your Instagram photos.";ctamDraw();return;}''')
# 3) no website: use the connected Instagram, if any
rep(''' CTAM.site=site;
 if(!site){ctamDraw();return;}''',
    ''' CTAM.site=site;
 if(!site&&!DEMO&&await ctamIgLoad())site=CTAM.site;
 if(!site){ctamDraw();return;}''')
# 4) "no photos on your website": offer Instagram as a photo source
rep('''so your mailer uses your brand colors.</div>''',
    '''so your mailer uses your brand colors.</div>'+ctamIgOffer()+\'''')

JS = r'''
''' + MARK + r'''
function ctamIgOffer(){
 if(CTAM.scan&&CTAM.scan.source==="instagram")return '<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:10px"><span style="font-size:12.5px;color:#0F1115">Posted new photos?</span>'
  +'<button class="btn btn-ghost" style="padding:6px 12px;font-size:12.5px" onclick="ctamIgStart()">Refresh from Instagram</button>'
  +'<a href="#" onclick="ctamIgDisconnect();return false" style="font-size:12.5px;color:#0F1115">Disconnect Instagram</a></div>';
 return '<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:10px"><span style="font-size:12.5px;color:#0F1115">Photos on Instagram instead?</span>'
  +'<button class="btn btn-ghost" style="padding:6px 12px;font-size:12.5px" onclick="ctamIgStart()">Connect Instagram</button></div>';
}
async function ctamIgDisconnect(){
 if(typeof confirmModal==="function"&&!(await confirmModal({title:"Disconnect Instagram?",message:"We'll delete the photos we copied from your Instagram. You can connect again any time.",okText:"Disconnect",cancelText:"Keep it"})))return;
 try{
  var tok=(typeof S!=="undefined"&&S&&S.token)||"";
  var r=await fetch(FN+"/instagram-connect",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+tok},body:JSON.stringify({action:"disconnect"})});
  if(!r.ok)throw 0;
  CTAM.scan=null;CTAM.site="";ctamDraw();ctToast("Instagram disconnected. We deleted the copied photos.","success");
 }catch(e){ctToast("Couldn't disconnect right now. Please try again.","error");}
}
async function ctamIgStart(){
 if(typeof DEMO!=="undefined"&&DEMO){ctToast("Demo — in the real app this opens Instagram's own sign-in. Clicktide only gets to see your posts' photos.","info");return;}
 try{
  var tok=(typeof S!=="undefined"&&S&&S.token)||"";
  if(!tok){ctToast("Please log in first.","error");return;}
  var r=await fetch(FN+"/instagram-connect",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+tok},body:JSON.stringify({action:"start",return_to:location.origin})});
  var d=await r.json().catch(function(){return {};});
  if(d&&d.url&&/^https:\/\/www\.facebook\.com\/dialog\/oauth\?/.test(d.url)){location.href=d.url;return;}
  ctToast((d&&d.error)||"Instagram couldn't be connected right now.","error");
 }catch(e){ctToast("Instagram couldn't be connected right now.","error");}
}
// Loads the photos copied from the owner's Instagram (no website on file).
async function ctamIgLoad(){
 try{
  var tok=(typeof S!=="undefined"&&S&&S.token)||"";
  if(!tok)return false;
  var r=await fetch(FN+"/instagram-connect",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+tok},body:JSON.stringify({action:"status"})});
  var d=await r.json().catch(function(){return {};});
  if(!d||!d.connected||!d.scan)return false;
  CTAM.site="instagram.com/"+String(d.username||"").replace(/[^A-Za-z0-9._]/g,"");
  CTAM.scan=d.scan;
  return true;
 }catch(e){return false;}
}
// Coming back from Meta's sign-in
(function(){
 try{
  var q=new URLSearchParams(location.search),ig=q.get("ig");if(!ig)return;
  q.delete("ig");history.replaceState({},"",location.pathname+(q.toString()?"?"+q.toString():"")+(location.hash==="#_=_"?"":location.hash));
  // land on the dashboard (where the mailer card is), not the homepage
  setTimeout(function(){try{if(typeof S!=="undefined"&&S&&S.token&&scr!=="dash"){scr="dash";dpg="overview";R();}}catch(e){}},600);
  var msg={connected:["Instagram connected. Your mailer now uses your Instagram photos.","success"],
   no_photos:["Instagram connected, but we didn't find photos we could use yet.","info"],
   cancelled:["Instagram wasn't connected.","info"],
   expired:["That Instagram sign-in took too long. Please try again.","error"],
   no_account:["We couldn't find an Instagram business account on that login.","error"],
   not_business:["Instagram needs to be a Business or Creator account. You can switch for free in Instagram's settings.","error"]}[ig]||["Instagram couldn't be connected. Please try again.","error"];
  setTimeout(function(){try{ctToast(msg[0],msg[1]);}catch(e){}},1200);
 }catch(e){}
})();
'''
rep('function ctAutoMailerSlot(){', JS + '\nfunction ctAutoMailerSlot(){')
# 5) wording when the photos came from Instagram
rep("We didn\\'t find photos we could use on your website",
    "We didn\\'t find photos we could use on your '+(CTAM.scan&&CTAM.scan.source===\"instagram\"?\"Instagram\":\"website\")+'")
open(path, "w", encoding="utf-8").write(s)
print("patched")
