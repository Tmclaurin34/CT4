#!/usr/bin/env python3
"""Demo sign-up walk-through for the redesign preview (2026-11-28).
?demo=signup opens the real sign-up screens with DEMO on: no account is created, no register
is connected, no checkout opens, and nothing is saved to the visitor's browser progress.
At the payment step it explains what really happens and drops into the demo dashboard."""
import sys, pathlib
p = pathlib.Path(sys.argv[1]); s = p.read_text(encoding="utf-8")
if "startDemoSignup" in s: print("already applied"); sys.exit(0)
BOOT = 'try{if(new URLSearchParams(location.search).get("demo")==="1"){startDemo();}else{R();}}catch(e){ctRecoveryUI();}'
assert s.count(BOOT) == 1, "boot anchor"
BLOCK = r'''// ---- Demo sign-up walk-through (?demo=signup) — preview, 2026-11-28 --------------------
// Shows the real sign-up screens with DEMO on. Nothing is created, connected, charged or saved.
var DEMO_SIGNUP=false;
function demoSignupRibbon(){
  return '<div style="background:#0B62D6;color:#FFFFFF;display:flex;align-items:center;justify-content:center;gap:12px;flex-wrap:wrap;padding:9px 14px;font-size:12.5px;font-weight:600;text-align:center;line-height:1.4;border-radius:10px;margin:0 0 14px">Demo sign-up — make up any details. No account is created and nothing is charged or sent. <button onclick="exitDemo()" style="background:rgba(255,255,255,.18);color:#FFFFFF;border:1px solid rgba(255,255,255,.55);border-radius:7px;padding:5px 13px;font-size:12px;font-weight:700;cursor:pointer">Exit demo</button></div>';
}
function startDemoSignup(){
  DEMO=true;DEMO_SIGNUP=true;buildDemoData();
  S=null;bizLock=null;
  obS=0;obCat=null;obB=null;obP=null;obC=false;obAwaitConfirm=false;obAddrOverride=false;obCampaignSkipped=false;
  scr="onboard";
  try{history.replaceState({},"","?demo=signup");}catch(e){}
  R();
}
function demoSignupFinish(){
  var biz=obN,mail=(S&&S.user&&S.user.email)||obE||"demo@goclicktide.com";
  DEMO_SIGNUP=false;startDemo();
  if(biz&&DEMO_BIZ){DEMO_BIZ.business_name=biz;}
  if(S&&S.user)S.user.email=mail;
  R();
}
(function(){
  var _save=saveOnboardingProgress;saveOnboardingProgress=function(){if(DEMO)return;return _save.apply(this,arguments);};
  var _plan=saveSelectedPlan;saveSelectedPlan=function(plan){if(DEMO){obPl=normalizePlan(plan)||obPl||"Growth";return obPl;}return _plan.apply(this,arguments);};
  var _ob=onboard;onboard=function(){var h=_ob.apply(this,arguments);return DEMO_SIGNUP?h.replace(/(<div[^>]*>)/,'$1'+demoSignupRibbon()):h;};
  var _signup=oSignup;oSignup=async function(){
    if(!DEMO_SIGNUP)return _signup.apply(this,arguments);
    var g=function(id,d){var el=document.getElementById(id);return el?el.value:d;};
    var e=g("oE",obE),pw=g("oPw",obPw),n=g("oN",obN),nm=g("oNm",obNm),ph=g("oPh",obPh),bph=g("oBph",obBph),bem=g("oBem",obBem),
        addr=g("oAddr",obAddr),addr2=g("oAddr2",obAddr2),city=g("oCity",obCity),st=g("oState",obState),zip=g("oZip",obZip);
    var err=document.getElementById("oErr");
    obE=e;obN=n;obNm=nm;obPh=ph;obBph=bph;obBem=bem;obAddr=addr;obAddr2=addr2;obCity=city;obState=st;obZip=zip;obPw="";
    var v=validSignup({name:nm,email:(S&&S.user&&S.user.email)||e,phone:ph,pw:S?"unchanged":pw,biz:n,bphone:bph,bemail:bem,address:addr,city:city,state:st,zip:zip});
    if(v){if(err){err.textContent=v;err.style.display="block";}return;}
    if(!S&&!document.getElementById("oAgree")?.checked){if(err){err.textContent="Please agree to the Terms, Privacy Policy, Billing Policy, and service authorization.";err.style.display="block";}return;}
    S={token:"DEMO",user:{id:"demo-user",email:e}};bizLock=DEMO_BIZ;
    if(DEMO_BIZ&&n)DEMO_BIZ.business_name=n;
    ctToast("Demo — no account was created. In the real sign-up, this step creates your account.","info");
    obS=2;R();window.scrollTo(0,0);
  };
  var _con=oCon;oCon=function(){
    if(!DEMO_SIGNUP)return _con.apply(this,arguments);
    var b=document.getElementById("cBtn");if(b){b.textContent="Connecting...";b.disabled=true;}
    var nm=(typeof OAUTH_LABEL!=="undefined"&&OAUTH_LABEL[obP])||(obP?obP.charAt(0).toUpperCase()+obP.slice(1):"your register");
    ctToast("Demo — in the real sign-up this opens "+nm+"'s own secure sign-in. Pretending it's connected.","info");
    setTimeout(function(){obC=true;R();window.scrollTo(0,0);},1200);
  };
  var _pay=oPay;oPay=async function(){
    if(!DEMO_SIGNUP)return _pay.apply(this,arguments);
    var ok=await confirmModal({title:"Payment step (demo)",
      message:"In the real sign-up, this opens secure Stripe checkout for the "+selectedPlan()+" plan. The first 30 days are free, and you can cancel during the trial without being charged.\n\nNo card is needed in this demo. Next you'll see the dashboard filled with sample customers.",
      okText:"Open my demo dashboard →",cancelText:"Go back"});
    if(ok)demoSignupFinish();
  };
})();
'''
s = s.replace(BOOT, BLOCK + 'try{var _dm=new URLSearchParams(location.search).get("demo");if(_dm==="1"){startDemo();}else if(_dm==="signup"){startDemoSignup();}else{R();}}catch(e){ctRecoveryUI();}')
# exitDemo must also clear the sign-up flag
EX = 'function exitDemo(){\n  DEMO=false;S=null;bizLock=null;DEMO_DATA=null;'
assert s.count(EX) == 1, "exitDemo anchor"
s = s.replace(EX, 'function exitDemo(){\n  DEMO=false;S=null;bizLock=null;DEMO_DATA=null;if(typeof DEMO_SIGNUP!=="undefined")DEMO_SIGNUP=false;')
p.write_text(s, encoding="utf-8"); print("applied")
