#!/usr/bin/env python3
"""Win-back autopilot on the dashboard (PREVIEW, 2026-11-29). Needs the plan card patches (spPlanCard).
Owner: "build autopilot" (connect once, tap Start, it runs itself).

Reads clicktide_autopilot_status() (owner-only, MFA-aware). Owner: "it's so much on the screen", so it is
folded into the existing green "Your plan is running" strip, no separate box and no "autopilot" wording:
1. The strip's second line becomes the latest result ("Since Oct 29: 3 came back · +$612 · cost $6")
   plus "See history". Before any result it keeps the original sentence. A step paused since the last
   result shows once as one amber line.
2. "See history" opens one short line per entry (full sentence on tap), dots: green = done,
   amber = changed to protect money / waiting on you, red = needs you.
3. On the Overview, a red "Needs your attention" banner when the business's sales system is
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


# 1) Inside the running strip: the result line, and the (hidden) history under it.
rep("""<div style="font-size:13px;color:#1F5136;margin-top:4px">Clicktide handles it from here. Win-back stops on its own for anyone who comes back, and every gift waits for your OK.</div>""",
    """<div id="ctApLine" style="font-size:13px;color:#1F5136;margin-top:4px">'+ctApLineInner()+'</div>""")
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
function ctApPaint(){var a=document.getElementById("ctApBox");if(a){a.innerHTML=ctApInner();a.hidden=!CTAP.open;}var l=document.getElementById("ctApLine");if(l)l.innerHTML=ctApLineInner();var b=document.getElementById("ctApAttn");if(b)b.innerHTML=ctApAttnInner();}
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
 var rows=ctApRows().slice(0,8);if(!rows.length)return "";
 if(!document.getElementById("ctApCss")){var st=document.createElement("style");st.id="ctApCss";st.textContent=".ctap-li>summary::-webkit-details-marker{display:none}.ctap-li:first-child{border-top:0!important}";document.head.appendChild(st);}
 return '<div style="padding:4px 18px;border-radius:18px;background:#F6F7F9;margin:-6px 0 16px">'+rows.map(ctApLi).join("")+'</div>';
}
function ctApLatest(k){var r=ctApRows();for(var i=0;i<r.length;i++)if(r[i].kind===k)return r[i];return null;}
// The strip's second line: the latest result (or the original sentence before there is one) + See history.
function ctApLineInner(){
 var rows=ctApRows(),rv=ctApLatest("review"),ps=ctApLatest("step_paused");
 var main=rv?ctApE(ctApShort(rv)):"Clicktide handles it from here. Win-back stops on its own for anyone who comes back, and every gift waits for your OK.";
 var link=rows.length?' · <a href="#" onclick="ctApToggle();return false" style="color:#14532D;font-weight:700;white-space:nowrap">'+(CTAP.open?"Hide history":"See history")+'</a>':'';
 var amber=(ps&&(!rv||new Date(ps.at)>new Date(rv.at)))?'<div style="display:flex;align-items:center;gap:7px;margin-top:6px;color:#0F1115"><span style="width:8px;height:8px;border-radius:50%;background:#E0A100;flex-shrink:0"></span>'+ctApE(ctApShort(ps))+'</div>':'';
 return main+link+amber;
}
function ctApToggle(){CTAP.open=!CTAP.open;ctApPaint();}
function ctApAttnInner(){
 var s=CTAP.d&&CTAP.d.state;if(!s||!s.needs_attention)return "";
 var m={not_connected:"Your sales system is disconnected, so new visits aren't coming in.",
        sync_failing:"We can't read new sales from your sales system right now.",
        sync_stale:"No new sales have come in for over a day."}[s.needs_attention]||"Your sales system needs attention.";
 return '<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:14px 18px;border-radius:18px;background:#FDECEC;margin-bottom:16px">'
  +'<div style="flex:1;min-width:220px;font-size:13.5px;color:#0F1115;line-height:1.45"><b style="color:#B42318">Needs your attention:</b> '+m+' Reconnect it so customers who already came back don\'t get win-back messages.</div>'
  +'<button class="btn btn-gold" style="font-size:13px" onclick="dGo(\'settings\')">Reconnect</button></div>';
}
function ctApBox(){setTimeout(ctApLoad,0);return '<div id="ctApBox"'+(CTAP.open?'':' hidden')+'>'+ctApInner()+'</div>';}
function ctApAttn(){setTimeout(ctApLoad,0);return '<div id="ctApAttn">'+ctApAttnInner()+'</div>';}""")

open(path, "w", encoding="utf-8").write(s)
print("patched")
