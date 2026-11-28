#!/usr/bin/env python3
"""Plan quiz results v2 (2026-11-28, reviewer feedback; needs plan_quiz_tailor_patch.py):
- A short "building your plan" screen that walks through the real steps it takes with the
  owner's own answers (business, rhythm -> first-touch day, channels, offer, tone, campaign count).
  It re-runs whenever an answer changes.
- The results page is built from the answers: a per-business headline, the exact timeline of
  touches (day, channel, cost) for every goal picked, a sample message in their tone with their
  business name and offer, and what it costs / which plans it fits. No made-up statistics."""
import sys, pathlib
p = pathlib.Path(sys.argv[1]); s = p.read_text(encoding="utf-8")
if "function spqResultsHtml" in s: print("already applied"); sys.exit(0)
assert "function spqKind" in s, "run plan_quiz_tailor_patch.py first"
start = s.index("return bar+'<div style=\"font:800 20px/1.25 Nunito,sans-serif;color:#0F1115;margin-bottom:6px\">Here\\'s your plan</div>'")
end = s.index("+rows+btn+back;", start) + len("+rows+btn+back;")
s = s[:start] + "return bar+spqResultsHtml()+'<div style=\"font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#8A9099;margin:16px 0 2px\">Your answers</div>'+rows+btn+back;" + s[end:]
A = "  var rows=qs.map(function(q,i){"
assert s.count(A) == 1, "rows anchor"
s = s.replace(A, "  if(SPQ._sig!==spqSig()){setTimeout(spqRunCalc,30);return bar+spqCalcHtml();}\n" + A)
B = "function spqBlock(ctx){"
assert s.count(B) == 1, "block anchor"
s = s.replace(B, r'''// ---- "Building your plan" + results built from the answers (2026-11-28) ----
function spqSig(){var o={};Object.keys(SPQ).forEach(function(k){if(k!=="step"&&k.charAt(0)!=="_")o[k]=SPQ[k];});o._b=spqBizId();o._p=(typeof obP!=="undefined"&&obP)||"";return JSON.stringify(o);}
function spqBizName(){try{return (typeof obN!=="undefined"&&obN)||(typeof bizLock!=="undefined"&&bizLock&&bizLock.business_name)||"your business";}catch(e){return "your business";}}
function spqBizLabel(){try{var b=getBizById(spqBizId());return (b&&b.l)||"Your business";}catch(e){return "Your business";}}
function spqChanWords(){var c=[];if(spqHas("channels","email"))c.push("email");if(spqHas("channels","sms"))c.push("texts");if(spqHas("channels","postcard"))c.push("mailed postcards");if(spqHas("channels","gift"))c.push("branded gifts");return c.length?c.join(", ").replace(/, ([^,]*)$/," and $1"):"email";}
function spqCalcSteps(){
  var W=spqWords(),d=spqDays(),off=spqOfferText(),n=spqSteps().length,out=[];
  out.push("Reading your business: "+spqBizLabel());
  if(spqHas("goals","winback"))out.push("Matching your "+W.who+"' rhythm ("+spqLabel(SPQ_FQ,SPQ.freq).toLowerCase()+") → first check-in at day "+d[0]);
  out.push("Choosing how to reach them: "+spqChanWords());
  out.push(off?"Setting your offer: "+off:"No discount — a sincere thank-you");
  out.push("Writing your messages in a "+(SPQ.tone==="pro"?"warm, professional":"friendly, casual")+" voice");
  out.push("Building "+n+" campaign"+(n===1?"":"s")+" for "+spqBizName());
  return out;
}
function spqCalcHtml(){
  var st=spqCalcSteps();
  return '<div id="spqCalc" style="padding:6px 0 4px"><div style="font:800 20px/1.25 Nunito,sans-serif;color:#0F1115;margin-bottom:4px">Building your plan…</div>'
    +'<div style="font-size:13px;color:#646A73;margin-bottom:14px">Putting your answers together for '+spqEsc(spqBizName())+'.</div>'
    +'<div style="height:6px;border-radius:6px;background:#EEF0F2;overflow:hidden;margin-bottom:14px"><div id="spqCalcBar" style="height:100%;width:4%;background:#0F1115;border-radius:6px;transition:width .45s ease"></div></div>'
    +st.map(function(t,i){return '<div class="spqCs" data-i="'+i+'" style="display:flex;align-items:center;gap:10px;padding:7px 0;font-size:13.5px;color:#B4B8BF;transition:color .3s"><span class="spqCi" style="flex-shrink:0;width:20px;height:20px;border-radius:50%;border:2px solid #E1E3E7;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:800;color:#FFFFFF"></span><span>'+spqEsc(t)+'</span></div>';}).join("")
    +'<style>@keyframes spqSpin{to{transform:rotate(360deg)}}</style></div>';
}
function spqRunCalc(){
  if(window._spqCalcRun)return;var root=document.getElementById("spqCalc");if(!root)return;
  window._spqCalcRun=1;var rows=root.querySelectorAll(".spqCs"),bar=document.getElementById("spqCalcBar"),i=0,sig=spqSig();
  function tick(){
    if(!document.body.contains(root)){window._spqCalcRun=0;return;}
    if(i>0){var pr=rows[i-1],pi=pr.querySelector(".spqCi");pr.style.color="#0F1115";pi.style.animation="";pi.style.border="2px solid #16A34A";pi.style.background="#16A34A";pi.innerHTML="&#10003;";}
    if(i<rows.length){var r=rows[i],ic=r.querySelector(".spqCi");r.style.color="#3B3F46";ic.style.border="2px solid #E1E3E7";ic.style.borderTopColor="#0F1115";ic.style.animation="spqSpin .7s linear infinite";if(bar)bar.style.width=Math.round(((i+1)/rows.length)*100)+"%";i++;setTimeout(tick,520+Math.round(Math.random()*260));}
    else{setTimeout(function(){window._spqCalcRun=0;SPQ._sig=sig;spqRefresh();},420);}
  }
  tick();
}
function spqWhen(t){
  var web=spqKind()==="web",m;
  if((m=/^(\d+)-day inactive/.exec(t)))return "Day "+m[1]+" without "+(web?"an order":"a visit");
  if(/day 2\)/.test(t))return "Day 2 after their first "+(web?"order":"visit");
  if(/day 12\)/.test(t))return "Day 12, if they haven't come back";
  if(/day 30\)/.test(t))return "Day 30, if they still haven't";
  if(/5th Visit/.test(t))return "Their 5th "+(web?"order":"visit");
  if(/Anniversary/.test(t))return "1 year after their first "+(web?"order":"visit");
  if(/\$500/.test(t))return "Right after a $500+ order";
  if(/Loyalty/.test(t))return "When they become one of your VIPs";
  return t;
}
function spqHow(c){
  var sms=spqHas("channels","sms");
  if(c.campaign_type==="postcard")return ["Mailed postcard","$1.50"];
  if(c.campaign_type==="physical_gift")return ["Branded gift with your logo","Gift price · you approve each"];
  var base=sms?"Email + text":"Email";
  if(c.campaign_type==="digital_gift")return [base+" with a one-time code","Included"];
  return [base,"Included"];
}
function spqGroupOf(c){var n=c.name||"";if(/^Playbook:/.test(n))return "Win back "+spqWords().who+" who stop coming";if(/^Welcome Journey:/.test(n))return "Turn first-timers into regulars";if(/5th visit|anniversary/i.test(n))return "Celebrate milestones";if(/big-order/i.test(n))return "Thank big spenders";if(/VIP/.test(n))return "Recognize your VIPs";return "Your plan";}
function spqResultsHtml(){
  var W=spqWords(),steps=spqSteps(),name=spqBizName(),off=spqOfferText(),sms=spqHas("channels","sms"),post=spqHas("channels","postcard"),gift=spqHas("channels","gift");
  var first=["winback","welcome","milestones","bigspend","vip"].filter(function(g){return spqHas("goals",g);})[0]||"winback";
  var head={winback:"Bring back "+W.who+" who drift away",welcome:"Turn first-timers into regulars",milestones:"Celebrate your regulars",bigspend:"Thank your big spenders",vip:"Recognize your VIPs"}[first];
  var sub=spqBizLabel();if(spqHas("goals","winback"))sub+=" · "+W.who+" "+(/book/.test(W.often)?"book ":/reorder/.test(W.often)?"reorder ":/renew/.test(W.often)?"buy ":"come in ")+spqLabel(SPQ_FQ,SPQ.freq).toLowerCase();
  var card=function(t,inner){return '<div style="border:1px solid #E7E8EB;border-radius:16px;padding:14px 16px;background:#FFFFFF;margin-bottom:10px"><div style="font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#8A9099;margin-bottom:8px">'+t+'</div>'+inner+'</div>';};
  var h='<div style="font-size:12.5px;font-weight:700;color:#16A34A;margin-bottom:4px">&#10003; Your plan is ready</div>'
    +'<div style="font:800 21px/1.25 Nunito,sans-serif;color:#0F1115">'+spqEsc(head)+'</div>'
    +'<div style="font-size:13px;color:#646A73;margin:3px 0 14px">'+spqEsc(name)+' · '+spqEsc(sub)+'</div>';
  if(spqHas("goals","winback")){var d=spqDays();
    h+=card("When Clicktide steps in",'<div style="font-size:13.5px;color:#3B3F46;line-height:1.6">Your '+W.who+' '+(/book/.test(W.often)?'book':/reorder/.test(W.often)?'reorder':'come in')+' <b style="color:#0F1115">'+spqLabel(SPQ_FQ,SPQ.freq).toLowerCase()+'</b>, so someone who\'s been away <b style="color:#0F1115">'+d[0]+' days</b> gets the first check-in. Clicktide also learns each person\'s own rhythm, so regulars who are on schedule never get a "we miss you."</div>');}
  var groups=[],gi={};steps.forEach(function(c){var g=spqGroupOf(c);if(!(g in gi)){gi[g]=groups.length;groups.push({t:g,r:[]});}groups[gi[g]].r.push(c);});
  var tl=groups.map(function(g){return '<div style="font-size:13.5px;font-weight:700;color:#0F1115;margin:6px 0 6px">'+spqEsc(g.t)+'</div>'+g.r.map(function(c,i){var hw=spqHow(c);return '<div style="display:flex;gap:10px;align-items:flex-start;padding:7px 0;border-top:'+(i?'1px solid #EEF0F2':'0')+'"><span style="flex-shrink:0;width:8px;height:8px;border-radius:50%;background:#0F1115;margin-top:6px"></span><div style="flex:1;min-width:0"><div style="font-size:13.5px;font-weight:600;color:#0F1115">'+spqEsc(spqWhen(c.trigger))+'</div><div style="font-size:12.5px;color:#646A73">'+spqEsc(hw[0])+'</div></div><div style="font-size:12px;font-weight:600;color:'+(hw[1]==="Included"?"#16A34A":"#3B3F46")+';text-align:right;flex-shrink:0;max-width:120px">'+spqEsc(hw[1])+'</div></div>';}).join("");}).join("");
  h+=card("Your timeline · "+steps.length+" touch"+(steps.length===1?"":"es"),tl+((spqHas("goals","winback")||spqHas("goals","welcome")||gift)?'<div style="font-size:12px;color:#646A73;margin-top:6px">'+[(spqHas("goals","winback")||spqHas("goals","welcome"))?(spqHas("goals","winback")&&spqHas("goals","welcome")?"Win-back and welcome touches stop":spqHas("goals","winback")?"Win-back touches stop":"Welcome touches stop")+" as soon as someone comes back":"",gift?"every gift waits for your OK":""].filter(Boolean).join(", and ").replace(/^./,function(x){return x.toUpperCase();})+'.</div>':''));
  var M=spqMsgs(false),key={winback:"m1",welcome:"w1",milestones:"v5",bigspend:"big",vip:"vip"}[first];
  var msg=String(M[key]||"").replace(/\{\{first_name\}\}/g,"Maria").replace(/\{\{business_name\}\}/g,name);
  h+=card("A message Maria might get",'<div style="background:#F6F7F9;border-radius:14px 14px 14px 4px;padding:11px 13px;font-size:13.5px;color:#0F1115;line-height:1.55">'+spqEsc(msg)+'</div><div style="font-size:11.5px;color:#8A9099;margin-top:6px">'+(sms?"By email and text":"By email")+' · '+(SPQ.tone==="pro"?"warm and professional":"friendly and casual")+(off?' · with a one-time code':'')+' · you can edit every word</div>');
  var cost=[["Email","Included on every plan"]];
  if(sms)cost.push(["Texts","Included on Growth and Scale"]);
  if(post)cost.push(["Mailed postcards","$1.50 each, only when one mails"]);
  if(gift)cost.push(["Branded gifts","Priced per gift, only when you approve one"]);
  if(off)cost.push(["Your offer",spqEsc(off.charAt(0).toUpperCase()+off.slice(1))+", one use per customer"]);
  h+=card("What it costs",cost.map(function(r){return '<div style="display:flex;justify-content:space-between;gap:10px;padding:4px 0;font-size:13px"><span style="color:#3B3F46">'+r[0]+'</span><span style="color:#0F1115;font-weight:600;text-align:right">'+r[1]+'</span></div>';}).join("")
    +'<div style="font-size:12.5px;font-weight:600;color:'+(sms?'#0F1115':'#16A34A')+';margin-top:8px">'+(sms?'Texts need the Growth or Scale plan.':'&#10003; Everything you picked works on every plan, including Local.')+'</div>');
  return h;
}
function spqBlock(ctx){''')
p.write_text(s, encoding="utf-8"); print("applied")
