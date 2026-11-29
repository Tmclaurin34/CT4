#!/usr/bin/env python3
"""Subscription / membership businesses: "Your members" card (PREVIEW, 2026-11-29).
Needs plan_card_visual_patch.py (runs after it).

Owner: "does this work for subscription businesses, how is it going to determine?" and
"what if they change their card?". A monthly payment is not a visit, so for businesses whose
customers are on Stripe subscriptions the Overview shows members by what is really going on:
cancelled (incl. cancelling / paused), paying but not coming in (check-ins only), active.
Owner: "take the card feature out, that's just internal": a failed card is between the business
and its member, so those people simply count as members (no card group, no card message). Data: clicktide_member_summary (counts and sums only), refreshed through the read-only
member-sync function at most every 6 hours. A new card or a re-signup is judged across all of
the person's subscriptions, so they show as active again.

Start installs two "Plan: Members ..." campaigns (Members: cancelled / paying but not coming in). The live engine treats "Members:" triggers as unsupported (sends nothing) until
the member-aware campaign-runner ships after the Shopify review.
Demo: ?demo=1 with a gym/studio-type business, or ?demo=1&members=1.
Idempotent (MARK). Usage: python3 site-patches/member_card_patch.py <index.html>
"""
import sys

MARK = "/*ct-members*/"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)
if "/*ct-plan-visual*/" not in s:
    sys.exit("run plan_card_visual_patch.py first")

def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"anchor found {n} times: {old[:90]}")
    s = s.replace(old, new)

JS = r'''/*ct-members*/
var CTMS={d:null,busy:false,err:"",synced:false};
function ctMSDemoOn(){var bt=String((typeof bizLock!=="undefined"&&bizLock&&bizLock.business_type)||(typeof DEMO_BIZ!=="undefined"&&DEMO_BIZ&&DEMO_BIZ.business_type)||"").toLowerCase();
  var nav="";try{nav=String((performance.getEntriesByType("navigation")[0]||{}).name||"");}catch(e){}
  return /[?&]members=1/.test(location.search+" "+nav)||/gym|fitness|yoga|pilates|studio|crossfit|martial|karate|boxing|dance|climb|member|subscri|swim|tutor/.test(bt);}
// Demo: the sample customers as members of a $60/month gym (same people as the other pages).
function ctMSLocal(list){
  var n=(list||[]).length,price=60,o={members:n,active:0,not_coming:0,cancelled:0,cancelling:0,paused:0,at_risk_monthly:0,median_price:price,reachable:0,with_checkins:0,stripe:true,demo:true};
  (list||[]).forEach(function(x,i){var st=["active","active","not_coming","active","cancelled","active","active","not_coming","active","active","active","cancelling","active","active"][i%14];
    if(st==="cancelling"){o.cancelling++;o.cancelled++;}else o[st]++;
    if(st!=="active"){o.at_risk_monthly+=price;if(x.email||(x.phone&&x.sms_consent))o.reachable++;}
    o.with_checkins++;});
  return o;
}
async function ctMSLoad(){
  if(CTMS.busy||CTMS.d)return;CTMS.busy=true;
  try{
    if(typeof DEMO!=="undefined"&&DEMO){if(ctMSDemoOn()){if(typeof buildDemoData==="function"&&!DEMO_DATA)buildDemoData();CTMS.d=ctMSLocal(DEMO_DATA&&DEMO_DATA.customers);}else CTMS.d={members:0};}
    else{
      var tok=S&&S.token,r=await db.rpc("clicktide_member_summary",{},tok);
      if(r&&typeof r==="object"&&!r.error&&!r.code){
        var stale=!r.synced_at||(Date.now()-Date.parse(r.synced_at))>6*36e5;
        if(r.stripe&&stale&&!CTMS.synced){CTMS.synced=true;
          try{await fetch(FN+"/member-sync",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+tok},body:JSON.stringify({action:"sync"})});
            var r2=await db.rpc("clicktide_member_summary",{},tok);if(r2&&typeof r2==="object"&&!r2.error&&!r2.code)r=r2;}catch(e){}}
        CTMS.d=r;
      }else CTMS.err=(r&&(r.error||r.message))||"unavailable";
    }
  }catch(e){CTMS.err="unavailable";}
  CTMS.busy=false;
  try{if(CTMS.d&&CTMS.d.members>0&&typeof scr!=="undefined"&&scr==="dash"&&typeof dpg!=="undefined"&&(dpg==="overview"||dpg==="campaigns")&&typeof dLoad==="function")dLoad();}catch(e){}
}
// Rough, stated as an estimate: lapsing members sometimes come back in, a cancelled member rarely rejoins.
function ctMSModel(){
  var d=CTMS.d;if(!d||!(Number(d.members)>0))return null;
  var P=Number(d.median_price)||0,X=Number(d.cancelled)||0,N=Number(d.not_coming)||0,A=Number(d.active)||0;
  var kept=Math.round(N*.2+X*.08);if(!kept&&(N+X))kept=1;
  return {P:P,X:X,N:N,A:A,ending:Number(d.cancelling)||0,paused:Number(d.paused)||0,risk:Number(d.at_risk_monthly)||0,kept:kept,keptMo:Math.round(kept*P),checkins:Number(d.with_checkins)||0,members:Number(d.members)||0};
}
function ctMembersCard(){
  if(!CTMS.d){if(!CTMS.err)setTimeout(ctMSLoad,0);return "";}
  var M=ctMSModel();if(!M)return "";
  var f=function(n){return "$"+Math.round(n).toLocaleString();};
  var segs=[[M.X,"#d03b3b","Cancelled"],[M.N,"#fab219","Paying, not coming"],[M.A,"#0ca30c","Active"]].filter(function(x){return x[0]>0;});
  var tot=Math.max(1,M.members);
  var bar='<div style="display:flex;gap:2px;height:16px;margin:14px 0 8px">'+segs.map(function(x){return '<div title="'+x[0]+' '+x[2].toLowerCase()+' ('+Math.round(x[0]/tot*100)+'%)" style="flex:'+x[0]+';min-width:6px;background:'+x[1]+';border-radius:4px"></div>';}).join("")+'</div>';
  var legend='<div style="display:flex;gap:14px;flex-wrap:wrap;font-size:13px;color:#0F1115">'+segs.map(function(x){return '<span style="display:inline-flex;align-items:center;gap:6px"><span style="width:10px;height:10px;border-radius:3px;background:'+x[1]+'"></span><b>'+x[0].toLocaleString()+'</b> '+x[2]+'</span>';}).join("")+'</div>';
  var ic=function(n){return (typeof gI==="function")?gI(n,16,"#0F1115"):"";};
  var row=function(n,col,who,icon,what,muted){return '<div style="display:flex;align-items:center;gap:12px;padding:9px 0;border-top:1px solid #F0F1F3;font-size:13.5px"><span style="font:800 18px/1 Nunito,sans-serif;width:34px;text-align:right;color:'+col+'">'+n+'</span><span style="flex:1;font-weight:700;color:#0F1115">'+who+'</span><span style="display:flex;align-items:center;gap:6px;text-align:right;color:'+(muted?'#646A73':'#3B3F46')+'">'+(icon?ic(icon):'')+what+'</span></div>';};
  var rows='<div style="margin-top:12px">'
    +(M.X?row(M.X,"#d03b3b","Cancelled","mail","Come-back message, same day"):"")
    +(M.N?row(M.N,"#b07d00","Paying, not coming","people","“We miss you” before they cancel"):"")
    +row(M.A,"#0ca30c","Active","","Nothing sent",true)+'</div>';
  var tile=function(big,small,col){return '<div style="flex:1;min-width:96px;background:#F6F7F9;border-radius:14px;padding:12px 14px"><div style="font:800 22px/1.1 Nunito,sans-serif;color:'+col+'">'+big+'</div><div style="font-size:12px;color:#646A73;margin-top:3px">'+small+'</div></div>';};
  var tiles='<div style="display:flex;gap:8px;flex-wrap:wrap;margin:16px 0 4px">'+tile(f(M.risk)+"/mo","at risk ("+(M.X+M.N)+" members)","#d03b3b")+tile("+"+M.kept,"members kept","#1E874F")+tile("+"+f(M.keptMo)+"/mo","kept coming in","#1E874F")+'</div>';
  var det='<div id="ctMSDet" style="display:none;margin-top:12px;font-size:12.5px;color:#646A73;line-height:1.6">'
    +'Read from your Stripe memberships, not from payments: a monthly charge isn’t counted as a visit. '
    +'Someone who changes their card, has a payment issue or signs up again still counts as a member. '
    +(M.ending?M.ending+' of the cancelled are still paid up until their period ends. ':'')
    +(M.paused?M.paused+' are paused. ':'')
    +'“Paying, not coming” uses check-ins only'+(M.checkins?'':', so it starts once members check in with your Clicktide QR code')+'. '
    +'Clicktide never reads cards or payments. Members kept is an estimate, not a promise.</div>';
  return '<div class="dc" style="padding:20px 22px;margin-bottom:16px;border:1px solid rgba(11,98,214,.22)">'
    +'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;flex-wrap:wrap"><div style="font:800 20px/1.2 Nunito,sans-serif;color:#0F1115">Your members</div>'
    +'<a href="#" onclick="var e=document.getElementById(\'ctMSDet\');if(e)e.style.display=e.style.display===\'none\'?\'block\':\'none\';return false" style="font-size:12.5px;font-weight:600;color:#0F1115">Details</a></div>'
    +'<div style="font-size:13px;color:#646A73;margin-top:4px">'+M.members.toLocaleString()+' members · from Stripe'+(M.checkins?' + check-ins':'')+'</div>'
    +bar+legend+rows+tiles+det
    +'<div style="display:flex;gap:10px;margin-top:16px;flex-wrap:wrap"><button class="btn btn-gold" style="flex:1;min-width:170px;padding:12px 18px;font-size:14px" onclick="ctMembersStart(this)">Start my plan</button>'
    +'<button class="btn btn-ghost" style="flex:1;min-width:150px;padding:12px 18px;font-size:14px" onclick="window._ctMembersOff=true;dLoad()">Not now</button></div>'
    +'<div style="font-size:12px;color:#646A73;text-align:center;margin-top:8px">Nothing is sent until you tap Start.</div></div>';
}
async function ctMembersStart(btn){
  var uid=(typeof myId==="function")?myId():null,tok=(typeof S!=="undefined"&&S&&S.token)||SK,ch=(typeof spqHas==="function"&&spqHas("channels","sms"))?"email,sms":"email";
  var base={status:"active",user_id:uid,delay_days:0,gift_cost:0,gift_name:"Message Only",campaign_type:"message_only",delivery_channel:ch};
  var rows=[
    Object.assign({},base,{name:"Plan: Members paying but not coming in",trigger:"Members: paying but not coming in",cooldown_days:30,
      message:"Hi {{first_name}}, we haven’t seen you at {{business_name}} in a little while. Your membership is still active, and we’d love to see you this week!",
      sms_message:"{{business_name}}: we miss you! Your membership is still active, come see us this week."}),
    Object.assign({},base,{name:"Plan: Members cancelled",trigger:"Members: cancelled",cooldown_days:365,
      message:"Hi {{first_name}}, we’re sorry to see you go from {{business_name}}. If you ever want to come back, just reply to this email and we’ll get you set up again.",
      sms_message:"{{business_name}}: sorry to see you go! If you want to come back, just reply and we’ll set you up again."})
  ];
  if(typeof DEMO!=="undefined"&&DEMO){if(typeof ctToast==="function")ctToast("Demo — in the real app this turns on your member plan.","info");return;}
  if(btn){btn.disabled=true;btn.textContent="Setting up your plan…";}
  try{for(var i=0;i<rows.length;i++){var r=await db.ins("campaigns",rows[i],tok);if(r&&r.message&&!r.id&&!Array.isArray(r))throw new Error(r.message);}}
  catch(e){if(btn){btn.disabled=false;btn.textContent="Start my plan";}if(typeof ctToast==="function")ctToast("Couldn't set up your plan: "+e.message);return;}
  if(typeof dLoad==="function")dLoad();
}
'''
rep("function spPlanCard(c){", JS + "function spPlanCard(c){")
# Members first: a membership business sees its members, not the visit-based plan card.
rep("  if(!mine.length&&!window._spShowQuiz&&!window._ctPlanCustomize){var _rc=ctPlanReadyCard();if(_rc)return _rc;}",
    "  if(!spHas(c,\"Plan: Members\")&&!window._ctMembersOff&&!window._spShowQuiz&&!window._ctPlanCustomize){var _mc=ctMembersCard();if(_mc)return _mc;}\n"
    "  if(!mine.length&&!window._spShowQuiz&&!window._ctPlanCustomize){var _rc=ctPlanReadyCard();if(_rc)return _rc;}")
rep('var parts=[];if(spHas(c,"Playbook:"))parts.push("win-back");',
    'var parts=[];if(spHas(c,"Plan: Members"))parts.push("members");if(spHas(c,"Playbook:"))parts.push("win-back");')

open(path, "w", encoding="utf-8").write(s)
print("patched")
