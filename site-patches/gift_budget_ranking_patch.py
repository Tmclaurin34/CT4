#!/usr/bin/env python3
"""Gift budget + who gets gifts first (2026-11-28, preview; owner request).
Quiz: when branded gifts are picked, ask for a monthly gift budget; the loader ranks against it and
the results explain who gets gifts first. Demo Gifts page: a ranked "Who gets your gift budget"
list built from the demo customers with the same rules as the Gift Intelligence scope
(3+ visits, 60+ days a customer, drifting, mailing address, no one-timers; ranked by how likely
they are to come back x what they're worth; fills the budget in order; 1 in 5 held back to prove it).
Real (non-demo) accounts see nothing on the Gifts page until Gift Intelligence ships with the redesign."""
import sys, pathlib
p = pathlib.Path(sys.argv[1]); s = p.read_text(encoding="utf-8")
if "function giftBudgetCard" in s: print("already applied"); sys.exit(0)
assert "function spqResultsHtml" in s, "needs plan_quiz_results_patch.py"
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, "anchor: " + a[:70]
    s = s.replace(a, b)
rep('var SPQ={step:0,goals:["winback"],', 'var SPQ={step:0,giftBudget:"",goals:["winback"],')
rep('var SPQ_FQ=[', 'var SPQ_GB=[["50","$50 a month","About 3 small gifts"],["100","$100 a month","About 6 small gifts"],["250","$250 a month","About 15 small gifts"],["500","$500 a month","About 30 small gifts"],["later","I\'ll set it later","No gifts go out until you set a budget"]];\nvar SPQ_FQ=[')
rep('''  q.push({k:"offers",multi:true,''', '''  if(spqHas("channels","gift"))q.push({k:"giftBudget",t:"How much do you want to spend on gifts each month?",sub:"Clicktide gives gifts to the customers most likely to come back, and stays inside this.",o:SPQ_GB});
  q.push({k:"offers",multi:true,''')
rep('''  out.push(off?"Setting your offer: "+off:"No discount — a sincere thank-you");''', '''  if(spqHas("channels","gift"))out.push(SPQ.giftBudget&&SPQ.giftBudget!=="later"?"Planning your $"+SPQ.giftBudget+"/month gift budget around the "+W.who+" most likely to return":"Gifts wait until you set a monthly budget");
  out.push(off?"Setting your offer: "+off:"No discount — a sincere thank-you");''')
rep('''  var M=spqMsgs(false),key=''', '''  if(gift){var gb=SPQ.giftBudget,hasB=gb&&gb!=="later";
    h+=card("Who gets your gifts",'<div style="font-size:13.5px;color:#3B3F46;line-height:1.6">'+(hasB?'With <b style="color:#0F1115">$'+gb+' a month</b>, Clicktide ranks your drifting '+W.who+' and gives gifts first to the ones most likely to come back:':'Once you set a monthly budget, Clicktide ranks your drifting '+W.who+' and gives gifts first to the ones most likely to come back:')+'</div>'
      +'<div style="margin:8px 0 2px">'+[["Proven regulars","At least 3 visits and a customer for 2+ months. One-time visitors never get a gift."],["Slipped recently","They were on a steady rhythm and only just fell behind, so a gift now has the best chance."],["Worth the most","They spend the most with you over a year, so a gift protects the most money."]].map(function(r,i){return '<div style="display:flex;gap:10px;padding:5px 0"><span style="flex-shrink:0;width:22px;height:22px;border-radius:7px;background:#0F1115;color:#FFFFFF;font:800 12px Nunito,sans-serif;display:flex;align-items:center;justify-content:center">'+(i+1)+'</span><div><div style="font-size:13.5px;font-weight:600;color:#0F1115">'+r[0]+'</div><div style="font-size:12.5px;color:#646A73">'+r[1]+'</div></div></div>';}).join("")+'</div>'
      +'<div style="font-size:12px;color:#646A73;margin-top:4px">'+(hasB?'When the month\\'s budget is used up, the next names wait for next month. ':'')+'You approve every gift. 1 in 5 who qualify is held back, so you can see the gifts really bring people back.</div>');}
  var M=spqMsgs(false),key=''')
rep('if(gift)cost.push(["Branded gifts","Priced per gift, only when you approve one"]);', 'if(gift)cost.push(["Branded gifts",(SPQ.giftBudget&&SPQ.giftBudget!=="later")?"Up to $"+SPQ.giftBudget+"/month, you approve each":"Priced per gift, only when you approve one"]);')
# Demo Gifts page: ranked list
rep('el.innerHTML=paidBanner+intro+actions+brandBanner+body;', 'el.innerHTML=paidBanner+intro+actions+(typeof giftBudgetCard==="function"?giftBudgetCard(gifts):"")+brandBanner+body;')
rep('function spqBlock(ctx){', r'''// ---- Who gets your gift budget (demo preview of Gift Intelligence rules, 2026-11-28) ----
function giftBudgetRank(custs,budget,giftPrice){
  var day=864e5,now=Date.now(),pick=[],skip=[];
  (custs||[]).forEach(function(c){
    var v=Number(c.visits||0),spent=Number(c.total_spent||0),first=c.first_order_at?(now-new Date(c.first_order_at))/day:0,last=c.last_visit_at?(now-new Date(c.last_visit_at))/day:0;
    var nm=String(c.name||"Customer");
    if(v<3){skip.push([nm,v<=1?"Came once — never gets a gift":"Only "+v+" visits so far"]);return;}
    if(first<60){skip.push([nm,"Too new to judge"]);return;}
    var r=Math.max(7,(first-last)/Math.max(1,v-1)),over=last/r;
    if(over<1.3){skip.push([nm,"On their usual schedule"]);return;}
    if(!c.address){skip.push([nm,"No mailing address"]);return;}
    var avg=spent/Math.max(1,v),yr=avg*365/r;
    var lk=(over<=2.5&&v>=6)?"High":(over<=4)?"Medium":"Low",w={High:1,Medium:0.6,Low:0.3}[lk];
    var why=v+" visits, usually every "+Math.round(r)+" days, now "+Math.round(last)+" days away"+(lk==="High"?" — slipped recently":lk==="Low"?" — long gone":"");
    pick.push({n:nm,lk:lk,yr:yr,score:yr*w,why:why});
  });
  pick.sort(function(a,b){return b.score-a.score;});
  var left=budget,i=0;
  pick.forEach(function(p){i++;if(i%5===0){p.st="hold";return;}if(left>=giftPrice){p.st="gift";left-=giftPrice;}else p.st="next";});
  return {pick:pick,skip:skip,left:left};
}
function giftBudgetCard(gifts){
  try{
    if(typeof DEMO==="undefined"||!DEMO||!DEMO_DATA)return "";
    var budget=Number((SPQ&&SPQ.giftBudget&&SPQ.giftBudget!=="later")?SPQ.giftBudget:100);
    var prices=(gifts||[]).map(function(g){return Number(g.p||0);}).filter(function(x){return x>=5;}).sort(function(a,b){return a-b;});
    var gp=prices.length?prices[0]:15;
    var R0=giftBudgetRank(DEMO_DATA.customers,budget,gp),money=function(x){return "$"+Math.round(x).toLocaleString();};
    var col={High:"#16A34A",Medium:"#B7791F",Low:"#8A9099"};
    var st={gift:['Gets a gift','#16A34A'],next:['Next month','#646A73'],hold:['Held back to measure','#646A73']};
    var rows=R0.pick.map(function(p,i){return '<div style="display:flex;gap:10px;align-items:flex-start;padding:9px 0;border-top:'+(i?'1px solid #EEF0F2':'0')+'"><span style="flex-shrink:0;width:24px;height:24px;border-radius:8px;background:#0F1115;color:#FFFFFF;font:800 12px Nunito,sans-serif;display:flex;align-items:center;justify-content:center">'+(i+1)+'</span><div style="flex:1;min-width:0"><div style="font-size:14px;font-weight:700;color:#0F1115">'+giftEsc(p.n)+' <span style="font-size:11.5px;font-weight:700;color:'+col[p.lk]+'">· '+p.lk+' chance to come back</span></div><div style="font-size:12.5px;color:#646A73">'+giftEsc(p.why)+' · worth about '+money(p.yr)+'/yr</div></div><span style="flex-shrink:0;font-size:12px;font-weight:700;color:'+st[p.st][1]+'">'+st[p.st][0]+'</span></div>';}).join("");
    var _ord=function(x){return /once/.test(x[1])?0:/address/.test(x[1])?1:/new|Only/.test(x[1])?2:3;};var _seen={};var sk=R0.skip.slice().sort(function(a,b){return _ord(a)-_ord(b);}).filter(function(x){var k=x[1];_seen[k]=(_seen[k]||0)+1;return _seen[k]<=2;}).slice(0,6).map(function(x){return '<div style="display:flex;justify-content:space-between;gap:10px;font-size:12.5px;padding:3px 0"><span style="color:#3B3F46">'+giftEsc(x[0])+'</span><span style="color:#8A9099;text-align:right">'+giftEsc(x[1])+'</span></div>';}).join("");
    return '<div class="dc" style="padding:16px 18px;margin-bottom:16px"><div style="display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;align-items:baseline"><div style="font:800 18px/1.2 Nunito,sans-serif;color:#0F1115">Who gets your gift budget</div><div style="font-size:12.5px;color:#646A73">'+money(budget)+' this month · gifts from '+money(gp)+' · '+money(R0.left)+' left</div></div>'
      +'<div style="font-size:13px;color:#646A73;margin:4px 0 10px">Ranked by how likely each regular is to come back and what they\'re worth to you. You approve every gift.</div>'
      +(rows||'<div style="font-size:13px;color:#646A73">No regulars need a gift right now.</div>')
      +(sk?'<div style="font-size:11.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#8A9099;margin:12px 0 4px">Not getting a gift</div>'+sk:'')
      +'<div style="font-size:11.5px;color:#8A9099;margin-top:8px">1 in 5 who qualify is held back on purpose, so you can see the gifts really bring people back.</div></div>';
  }catch(e){return "";}
}
function spqBlock(ctx){''')
p.write_text(s, encoding="utf-8"); print("applied")
