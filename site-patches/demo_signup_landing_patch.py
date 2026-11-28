#!/usr/bin/env python3
"""Demo sign-up v2 (2026-11-28): ?demo=signup starts on the landing page. Every sign-up button
(Start free trial, Sign up, pricing) enters the demo sign-up; Log in opens the demo dashboard.
A slim fixed bar says it's a demo while on the site pages. Needs demo_signup_patch.py first."""
import sys, pathlib
p = pathlib.Path(sys.argv[1]); s = p.read_text(encoding="utf-8")
if "demoSignupBar" in s: print("already applied"); sys.exit(0)
A = '''  scr="onboard";
  try{history.replaceState({},"","?demo=signup");}catch(e){}
  R();
}'''
assert s.count(A) == 1, "startDemoSignup anchor"
s = s.replace(A, '''  scr="land";
  try{history.replaceState({},"","?demo=signup");}catch(e){}
  R();window.scrollTo(0,0);
}
function demoSignupBar(){
  var el=document.getElementById("ctDemoBar");
  var show=DEMO_SIGNUP&&scr!=="onboard"&&scr!=="dash";
  if(!show){if(el)el.remove();return;}
  if(el)return;
  el=document.createElement("div");el.id="ctDemoBar";
  el.style.cssText="position:fixed;right:14px;bottom:14px;z-index:9000;background:#0B62D6;color:#FFFFFF;border-radius:999px;padding:8px 10px 8px 16px;font:600 12.5px/1.3 Inter,system-ui,sans-serif;display:flex;align-items:center;gap:10px;box-shadow:0 10px 30px rgba(11,98,214,.35);max-width:calc(100vw - 104px)";
  el.innerHTML='<span>Demo — tap <b>Try it free</b> or <b>Start free trial</b> to try sign-up. Nothing is created or charged.</span><button onclick="exitDemo()" style="background:rgba(255,255,255,.18);color:#FFFFFF;border:1px solid rgba(255,255,255,.55);border-radius:999px;padding:4px 11px;font-size:12px;font-weight:700;cursor:pointer;white-space:nowrap">Exit</button>';
  document.body.appendChild(el);
}''')
B = "(function(){\n  var _save=saveOnboardingProgress;"
assert s.count(B) == 1, "wrapper anchor"
s = s.replace(B, '''(function(){
  var _go=go;go=function(x){
    if(!DEMO_SIGNUP)return _go.apply(this,arguments);
    if(x==="login"){ctToast("Demo — logging in opens the sample dashboard.","info");demoSignupFinish();return;}
    if(x==="onboard"){scr="onboard";R();window.scrollTo(0,0);return;}
    return _go.apply(this,arguments);
  };
  var _R2=R;R=function(){var r=_R2.apply(this,arguments);try{demoSignupBar();}catch(e){}return r;};
  var _save=saveOnboardingProgress;''')
p.write_text(s, encoding="utf-8"); print("applied")
