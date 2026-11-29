#!/usr/bin/env python3
"""Calm Overview: "monthly note" design, option C (PREVIEW, 2026-11-29). Needs autopilot_strip_patch.
Owner: "i feel like its so many messages going on", "need to find a new dashboard design to many
messages", then picked option C from the design canvas.

The Overview said the same result 3 times and "plan is running" twice. It now says each thing once:
- the red "Needs your attention" banner (only when the sales system is broken)
- before Start: the plan-ready / Start card as today (that IS the one thing that needs the owner)
- one note from Clicktide: "<Month>, from Clicktide" / "3 regulars came back and spent $612." /
  one plain line / a bar of the customer base in dollars (keeping / at risk / won back) /
  "See history" (what Clicktide did, one line each) · "Campaigns"
- the welcome-back mailer: the full card once a website is saved, otherwise ONE optional line
Removed from the Overview (still on their own pages): the "Win-back results" card, the
Day 14/30/45 drifting card, the at-a-glance numbers, the campaign list, recent shipments,
and the green plan strip (the note replaces it).
An account with no customers yet keeps the old "Looking for your customers" screen.
The chat bubble stays as a button but no longer pops up rotating questions on the dashboard.
Compare with the old layout: add ?calm=0.
Idempotent (MARK). Usage: python3 site-patches/calm_overview_patch.py <index.html>
"""
import sys

MARK = "/*ct-calm-overview*/"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)
if "/*ct-autopilot*/" not in s:
    sys.exit("missing prerequisite: autopilot_strip_patch")


def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"anchor found {n} times: {old[:90]}")
    s = s.replace(old, new)


# 1) The Overview draws the note instead of the stack of cards.
rep('el.innerHTML=paidBanner+ctMfaNudgeSlot(bal)+ctAutoMailerSlot()+(typeof spOverviewCard==="function"?spOverviewCard(c):"")+moneyHtml+',
    'if(typeof ctCalmOn==="function"&&ctCalmOn()&&u.length>0){el.innerHTML=paidBanner+ctMfaNudgeSlot(bal)+ctCalmOverview(u,c,{dorm:(typeof _dorm!=="undefined"&&_dorm)?_dorm.length:0,atRisk:(typeof _dv==="number")?_dv:0,won:(typeof _won==="number")?_won:0,rev:(typeof _rev==="number")?_rev:0,sent:(typeof _sentC==="number")?_sentC:0});}else '
    'el.innerHTML=paidBanner+ctMfaNudgeSlot(bal)+ctAutoMailerSlot()+(typeof spOverviewCard==="function"?spOverviewCard(c):"")+moneyHtml+')

# 2) The Droplist column board leaves the calm Overview alone.
rep('if(!el||dpg!=="overview"||el.querySelector(".dl-board"))return;',
    'if(!el||dpg!=="overview"||el.querySelector(".dl-board")||el.querySelector(".ct-calm"))return;')

# 3) "Nothing needs you" only while nothing does.
rep('var l=document.getElementById("ctApLine");if(l)l.innerHTML=ctApLineInner();',
    'var l=document.getElementById("ctApLine");if(l)l.innerHTML=ctApLineInner();var nd=document.getElementById("ctCalmNeeds");if(nd)nd.textContent=(CTAP.d&&CTAP.d.state&&CTAP.d.state.needs_attention)?"":"Nothing needs you.";')

# 4) The code.
rep('function ctApBox(){', MARK + r'''
function ctCalmOn(){return !/[?&]calm=0/.test(location.search);}
function ctCalmMoney(v){return "$"+Math.round(Number(v)||0).toLocaleString();}
function ctCalmOverview(u,c,o){
 var mine=(Array.isArray(c)?c:[]).filter(function(x){var n=String((x&&x.name)||"");return n.indexOf("Playbook:")===0||n.indexOf("Welcome Journey:")===0||n.indexOf("Plan:")===0;});
 var running=mine.length>0;
 var top=running?(((typeof spAutoStart==="function")?spAutoStart(c):"")||ctApAttn()):((typeof spOverviewCard==="function")?spOverviewCard(c):ctApAttn());
 return '<div class="ct-calm" style="max-width:680px;margin:8px auto 0">'+top+ctCalmNote(u,o,running)+(running?ctApBox():"")+ctCalmMailer()+'</div>';
}
function ctCalmNote(u,o,running){
 var all=u.reduce(function(a,x){return a+(Number(x.total_spent)||0);},0);
 var risk=Math.max(0,Number(o.atRisk)||0),won=Math.max(0,Number(o.rev)||0),keep=Math.max(0,Math.round(all-risk));
 var bar='<div role="img" aria-label="Keeping '+ctCalmMoney(keep)+', at risk '+ctCalmMoney(risk)+', won back '+ctCalmMoney(won)+'" style="display:flex;gap:2px;height:14px;border-radius:5px;overflow:hidden;margin-top:6px">'
  +(keep?'<div style="flex:'+keep+' 1 0;background:#0CA30C"></div>':'')+(risk?'<div style="flex:'+risk+' 1 0;background:#D03B3B"></div>':'')+(won?'<div style="flex:'+won+' 1 0;background:#0B62D6"></div>':'')+'</div>'
  +'<div style="display:flex;flex-wrap:wrap;gap:20px;font-size:13.5px;color:#3A3F47;margin-top:10px">'
  +'<span><b style="color:#0F1115">'+ctCalmMoney(keep)+'</b> keeping</span><span><b style="color:#0F1115">'+ctCalmMoney(risk)+'</b> at risk</span><span><b style="color:#0F1115">'+ctCalmMoney(won)+'</b> won back</span></div>';
 var box='padding:30px 34px;border-radius:24px;background:#F6F7F9;margin-bottom:14px';
 if(!running)return '<div style="'+box+'"><div style="font:800 17px/1.2 Nunito,sans-serif;color:#0F1115">Your customers, in dollars</div>'+bar+'</div>';
 var n=o.won,head;
 if(n>0)head=n+" regular"+(n===1?"":"s")+" came back and spent "+ctCalmMoney(o.rev)+".";
 else if(o.sent>0)head="We reached "+o.sent+" customer"+(o.sent===1?"":"s")+". Most come back 2 to 6 weeks after the first nudge.";
 else head="Your plan is watching "+u.length+" customer"+(u.length===1?"":"s")+".";
 var sub=(o.dorm>0?"We're reaching out to the "+o.dorm+" who "+(o.dorm===1?"is":"are")+" slipping. ":"No one is slipping right now. ")
  +'<span id="ctCalmNeeds">'+((CTAP.d&&CTAP.d.state&&CTAP.d.state.needs_attention)?"":"Nothing needs you.")+'</span>';
 var mon=new Date().toLocaleDateString(undefined,{month:"long"});
 return '<div style="'+box+'">'
  +'<div style="font:600 26px/1.1 Caveat,cursive;color:#3A3F47;margin-bottom:12px">'+mon+', from Clicktide</div>'
  +'<div style="font:800 28px/1.25 Nunito,sans-serif;color:#0F1115">'+ctApE(head)+'</div>'
  +'<div style="font-size:15.5px;line-height:1.55;color:#3A3F47;margin:12px 0 14px">'+sub+'</div>'
  +bar
  +'<div style="display:flex;flex-wrap:wrap;gap:18px;margin-top:18px;font-size:13.5px;font-weight:700">'
  +'<a href="#" onclick="ctApToggle();return false" style="color:#0F1115">See history</a>'
  +'<a href="#" onclick="dGo(\'campaigns\');return false" style="color:#0F1115">Campaigns</a></div>'
  +'</div>';
}
function ctCalmMailer(){
 var site=(typeof bizLock!=="undefined"&&bizLock&&bizLock.website)||"";
 if(site||window._ctShowMailer)return (typeof ctAutoMailerSlot==="function")?ctAutoMailerSlot():"";
 return '<div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;padding:14px 20px;border-radius:18px;border:1px solid #E7E8EB">'
  +'<span style="font-size:14px;color:#0F1115">Optional: add your website for a welcome-back mailer</span>'
  +'<button class="btn btn-ghost" style="font-size:13px" onclick="window._ctShowMailer=1;dLoad()">Add</button></div>';
}
function ctApBox(){''')

# 5) The chat bubble stays (a button), but stops popping up rotating questions on the dashboard.
rep('wrap.appendChild(teaser);wrap.appendChild(btn);document.body.appendChild(wrap);',
    'wrap.appendChild(teaser);wrap.appendChild(btn);document.body.appendChild(wrap);'
    'setInterval(function(){try{if(typeof scr!=="undefined"&&scr==="dash"&&!/[?&]calm=0/.test(location.search))teaser.style.display="none";}catch(e){}},700);')

open(path, "w", encoding="utf-8").write(s)
print("patched")
