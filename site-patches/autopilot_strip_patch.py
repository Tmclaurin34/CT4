#!/usr/bin/env python3
"""Win-back autopilot on the dashboard (PREVIEW, 2026-11-29). Needs the plan card patches (spPlanCard).
Owner: "build autopilot" (connect once, tap Start, it runs itself).

Reads clicktide_autopilot_status() (owner-only, MFA-aware) and shows:
1. Under "Your plan is running": "What autopilot did": the last 3 things it did in plain words
   (paused a losing postcard step, monthly results, connection fixed...), with a dot: green = done,
   amber = changed to protect money / waiting on you, red = needs you. Older ones behind "Show N more".
2. On the Overview, a red "Needs your attention" banner when the business's sales system is
   disconnected, failing or silent for a day, with a Reconnect button (opens Settings).
Test-mode entries (the hourly job before it goes live) are hidden unless ?planpreview=1.
Demo: sample history; add &apattn=1 to see the red banner.
Idempotent (MARK). Usage: python3 site-patches/autopilot_strip_patch.py <index.html>
"""
import sys

MARK = "/*ct-autopilot*/"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)


def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"anchor found {n} times: {old[:90]}")
    s = s.replace(old, new)


# 1) Under the running strip.
rep("""+'<button class="btn btn-ghost" style="font-size:13px" onclick="window._spShowQuiz=true;SPQ.step=0;dLoad()">Add more (optional)</button></div>'""",
    """+'<button class="btn btn-ghost" style="font-size:13px" onclick="window._spShowQuiz=true;SPQ.step=0;dLoad()">Add more (optional)</button></div>'+ctApBox()""")

# 2) The red banner on top of the Overview card, and the code.
rep("""function spOverviewCard(c){var a=(typeof spAutoStart==="function")?spAutoStart(c):"";if(a)return a;return spPlanCard(c);}""",
    """function spOverviewCard(c){var a=(typeof spAutoStart==="function")?spAutoStart(c):"";if(a)return ctApAttn()+a;return ctApAttn()+spPlanCard(c);}
""" + MARK + r"""
var CTAP={d:null,loading:false,err:null};
function ctApE(v){return (typeof giftEsc==="function")?giftEsc(v):String(v||"").replace(/[&<>"']/g,function(m){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[m];});}
function ctApDemo(){
 var now=Date.now(),d=function(n){return new Date(now-n*864e5).toISOString();},attn=/[?&]apattn=1/.test(location.search);
 var md=function(n){return new Date(now-n*864e5).toLocaleDateString(undefined,{month:"short",day:"numeric"});};
 // Matches the demo's own 30-day win-back numbers (9 customers reached, 3 back, $612).
 return {state:{status:"running",started_at:d(75),needs_attention:attn?"sync_failing":null},log:[
  {at:d(0.3),kind:"review",detail:{came_back:3,revenue:612,spent:6,from:d(31)},message:"Since "+md(31)+": 22 messages, 4 postcards and 0 gifts went out. 3 of those customers came back and spent about $612. Postcards and gifts cost $6.00."},
  {at:d(20),kind:"fixed",detail:{was:"sync_failing"},message:"Your sales system is connected again."},
  {at:d(21),kind:"needs_attention",detail:{problem:"sync_failing"},message:"We can't read new sales from your sales system right now. Reconnect it in Settings."},
  {at:d(31),kind:"review",detail:{came_back:5,revenue:940,spent:193.5,from:d(75)},message:"Since "+md(75)+": 41 messages, 9 postcards and 15 gifts went out. 5 of those customers came back and spent about $940. Postcards and gifts cost $193.50."},
  {at:d(33),kind:"step_paused",detail:{step:"gift",sent:15,came_back:1,cost:180,profit:0},message:"Paused the mailed gift step to protect your money: 15 customers got it, 1 came back. It cost $180 and brought about $0 in extra profit. Messages keep going. You can turn it back on any time."},
  {at:d(75),kind:"started",message:"Your plan is on. From here it runs by itself: new orders sync every hour and customers who come back stop getting messages."},
  {at:d(76),kind:"plan_ready",detail:{slipping:119,year_value:114030},message:"Your win-back plan is ready: 119 customers are slipping away, worth about $114,030 a year to you. Tap Start to turn it on."},
  {at:d(76),kind:"rhythm_ready",message:"Learned each customer's own visit rhythm from your sales history."}]};
}
async function ctApLoad(){
 if(CTAP.d||CTAP.loading||CTAP.err)return;CTAP.loading=true;
 try{
  if(typeof DEMO!=="undefined"&&DEMO)CTAP.d=ctApDemo();
  else{var r=await db.rpc("clicktide_autopilot_status",{},S&&S.token);if(r&&typeof r==="object"&&!r.error&&!r.code)CTAP.d=r;else CTAP.err=(r&&(r.error||r.message))||"unavailable";}
 }catch(e){CTAP.err=String(e&&e.message||e);}
 CTAP.loading=false;ctApPaint();
}
function ctApPaint(){var a=document.getElementById("ctApBox");if(a)a.innerHTML=ctApInner();var b=document.getElementById("ctApAttn");if(b)b.innerHTML=ctApAttnInner();}
function ctApShowTest(){return /[?&]planpreview=1/.test(location.search);}
function ctApRows(){var d=CTAP.d;if(!d||!Array.isArray(d.log))return [];return d.log.filter(function(x){return x&&x.message&&(!x.test||ctApShowTest());});}
function ctApDot(k){return k==="needs_attention"?"#D03B3B":(k==="step_paused"||k==="reminder"||k==="paused_by_owner")?"#E0A100":"#0CA30C";}
function ctApMoney(v){v=Number(v)||0;return "$"+(v%1&&v<100?v.toFixed(2):Math.round(v).toLocaleString());}
// One short line per note (owner: "make it one line"); the full sentence is one tap away.
function ctApShort(x){
 var t=x.detail||{},k=x.kind;
 var md=function(v){var dt=new Date(v);return isNaN(dt)?"":dt.toLocaleDateString(undefined,{month:"short",day:"numeric"});};
 if(k==="review"&&t.came_back!=null)return (t.from?"Since "+md(t.from):"Results")+": "+t.came_back+" came back · +"+ctApMoney(t.revenue)+" · cost "+ctApMoney(t.spent);
 if(k==="step_paused"&&t.cost!=null)return "Paused "+(t.step==="postcard"?"postcard":"gift")+" step: cost "+ctApMoney(t.cost)+", brought "+ctApMoney(t.profit);
 if(k==="needs_attention")return {not_connected:"Sales system disconnected",sync_failing:"Can't read new sales",sync_stale:"No new sales for a day"}[t.problem]||"Sales system needs attention";
 if(k==="fixed")return "Sales system reconnected";
 if(k==="started")return "Plan turned on";
 if(k==="resumed")return "Plan turned back on";
 if(k==="paused_by_owner")return "You paused the plan";
 if(k==="reminder")return "Reminded you: plan waiting for Start";
 if(k==="plan_ready")return "Plan ready: "+(t.slipping!=null?t.slipping+" slipping":"")+(t.year_value?" · "+ctApMoney(t.year_value)+"/yr":"");
 if(k==="rhythm_ready")return "Learned each customer's rhythm";
 return String(x.message||"").split(". ")[0];
}
function ctApLi(x){
 var dt=new Date(x.at),ds=isNaN(dt)?"":dt.toLocaleDateString(undefined,{month:"short",day:"numeric"});
 return '<details class="ctap-li" style="border-top:1px solid #E7E8EB"><summary style="display:flex;gap:10px;align-items:center;padding:9px 0;cursor:pointer;list-style:none">'
  +'<span style="width:9px;height:9px;border-radius:50%;background:'+ctApDot(x.kind)+';flex-shrink:0"></span>'
  +'<span style="flex:1;min-width:0;font-size:13px;color:#0F1115;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">'+ctApE(ctApShort(x))+(x.test?' <span style="font-size:11px;background:#E7E8EB;border-radius:999px;padding:1px 7px">test run</span>':'')+'</span>'
  +'<span style="font-size:12px;color:#0F1115;white-space:nowrap">'+ds+'</span></summary>'
  +'<div style="font-size:12.5px;color:#0F1115;line-height:1.45;padding:0 0 10px 19px">'+ctApE(x.message)+'</div></details>';
}
function ctApInner(){
 var rows=ctApRows();if(!rows.length)return "";
 if(!document.getElementById("ctApCss")){var st=document.createElement("style");st.id="ctApCss";st.textContent=".ctap-li>summary::-webkit-details-marker{display:none}";document.head.appendChild(st);}
 var rest=rows.slice(3);
 return '<div style="padding:14px 18px 8px;border-radius:18px;background:#F6F7F9;margin:-6px 0 16px">'
  +'<div style="font:800 15px/1.2 Nunito,sans-serif;color:#0F1115;margin-bottom:6px">What autopilot did</div>'
  +rows.slice(0,3).map(ctApLi).join("")
  +(rest.length?'<details style="margin-top:2px"><summary style="cursor:pointer;font-size:12.5px;color:#0F1115;padding:6px 0">Show '+rest.length+' more</summary>'+rest.map(ctApLi).join("")+'</details>':'')
  +'</div>';
}
function ctApAttnInner(){
 var s=CTAP.d&&CTAP.d.state;if(!s||!s.needs_attention)return "";
 var m={not_connected:"Your sales system is disconnected, so new visits aren't coming in.",
        sync_failing:"We can't read new sales from your sales system right now.",
        sync_stale:"No new sales have come in for over a day."}[s.needs_attention]||"Your sales system needs attention.";
 return '<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:14px 18px;border-radius:18px;background:#FDECEC;margin-bottom:16px">'
  +'<div style="flex:1;min-width:220px;font-size:13.5px;color:#0F1115;line-height:1.45"><b style="color:#B42318">Needs your attention:</b> '+m+' Reconnect it so customers who already came back don\'t get win-back messages.</div>'
  +'<button class="btn btn-gold" style="font-size:13px" onclick="dGo(\'settings\')">Reconnect</button></div>';
}
function ctApBox(){setTimeout(ctApLoad,0);return '<div id="ctApBox">'+ctApInner()+'</div>';}
function ctApAttn(){setTimeout(ctApLoad,0);return '<div id="ctApAttn">'+ctApAttnInner()+'</div>';}""")

open(path, "w", encoding="utf-8").write(s)
print("patched")
