#!/usr/bin/env python3
""""Your win-back plan is ready" card on REAL data (PREVIEW, 2026-11-29). Needs the sp* plan quiz.

Before a business has a plan running, the Overview (and Campaigns) shows one card built from the
business's own synced customers, via the read-only RPC clicktide_plan_estimate (rhythm-engine
verdicts drifting/at_risk; counts and sums only). It says who is slipping, what Clicktide will do,
the offer, what to expect and the estimated cost, with ONE "Start my plan" tap (installs the
win-back playbook through the existing spInstall; gifts still wait for approval) and a
"Customize it" link that opens the existing multiple-choice quiz. Nothing starts without the tap.
Demo: same card from the sample customers (computed in the browser).
Idempotent (MARK). Usage: python3 site-patches/plan_ready_real_patch.py <index.html>
"""
import sys

MARK = "/*ct-plan-real*/"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)
for need in ("function spPlanCard(c){", "async function spInstall(opts,btn){", "function spqDays(){"):
    if s.count(need) != 1:
        sys.exit("missing/duplicate anchor: " + need)

JS = r'''/*ct-plan-real*/
var CTPE={d:null,busy:false,err:""};
function ctPEMargin(){var bt=String((typeof bizLock!=="undefined"&&bizLock&&bizLock.business_type)||"").toLowerCase();
  return /salon|barber|nail|spa|beauty|gym|yoga|fitness|pilates|massage|lash|brow|tattoo|clinic|dental|med/.test(bt)?.60:/cafe|coffee|restaurant|bakery|food|bar|pizza|juice|tea/.test(bt)?.65:/retail|boutique|store|shop|apparel|clothing|gift|florist|flower/.test(bt)?.45:/auto|repair|mechanic|car|detail/.test(bt)?.50:.40;}
// Demo: the same totals the RPC returns, from the sample customers (rhythm = their own average gap).
function ctPELocal(list){
  var now=Date.now(),ticks=[],o={total:(list||[]).length,slipping:0,worth:0,reachable:0,median_ticket:0,elig_worth:0,elig_year:0,low_n:0,low_worth:0};
  (list||[]).forEach(function(x){
    var v=Number(x.visits||x.order_count||0),sp=Number(x.total_spent)||0;if(v<1||sp<=0)return;
    var t=sp/v;ticks.push(t);
    var fo=Date.parse(x.first_order_at||""),la=Date.parse(x.last_visit_at||x.last_order_at||"");
    if(v<2||isNaN(fo)||isNaN(la)||la<=fo)return;
    var iv=Math.max(7,(la-fo)/864e5/(v-1));if((now-la)/864e5<=1.5*iv)return;
    o.slipping++;if(x.email||(x.phone&&x.sms_consent))o.reachable++;
    var w=t*(90/iv);if(v>=3){o.worth++;o.elig_worth+=w;o.elig_year+=t*(365/iv);}else{o.low_n++;o.low_worth+=w;}
  });
  ticks.sort(function(a,b){return a-b;});o.median_ticket=ticks.length?ticks[Math.floor(ticks.length/2)]:0;
  return o;
}
async function ctPELoad(){
  if(CTPE.busy||CTPE.d)return;CTPE.busy=true;
  try{
    if(typeof DEMO!=="undefined"&&DEMO){if(typeof buildDemoData==="function"&&!DEMO_DATA)buildDemoData();CTPE.d=ctPELocal(DEMO_DATA&&DEMO_DATA.customers);}
    else{var r=await db.rpc("clicktide_plan_estimate",{},S&&S.token);if(r&&typeof r==="object"&&!r.error&&!r.code)CTPE.d=r;else CTPE.err=(r&&(r.error||r.message))||"unavailable";}
  }catch(e){CTPE.err="unavailable";}
  CTPE.busy=false;
  try{if(CTPE.d&&typeof scr!=="undefined"&&scr==="dash"&&typeof dpg!=="undefined"&&(dpg==="overview"||dpg==="campaigns")&&typeof dLoad==="function")dLoad();}catch(e){}
}
function ctPEModel(){
  var d=CTPE.d;if(!d||!(Number(d.slipping)>0))return null;
  var m=ctPEMargin(),W=Number(d.worth)||0,D=Number(d.slipping)||0,A=Number(d.median_ticket)||0;
  var credit=A<15?0:Math.max(5,Math.round(A*.1/5)*5);
  var minS=credit?Math.ceil(Math.max(credit/(m*.5),.75*A)/5)*5:0;
  var back=W?Math.max(1,Math.round(W*.13)):Math.round((Number(d.low_n)||0)*.08);
  var avgW=W?(Number(d.elig_worth)||0)/W:0;
  var BASE=.077,extra=W*(.13-BASE);
  var cards=Math.round(D*.4),cardCost=cards*1.5,cred=credit?back*.55*credit:0;
  var profit=Math.max(0,Math.round(extra*avgW*m-cardCost-cred));
  return {D:D,W:W,R:Number(d.reachable)||0,yr:Math.round(Number(d.elig_year)||0),credit:credit,minS:minS,back:back,profit:profit,cards:cards,cardCost:cardCost,cred:Math.round(cred)};
}
function ctPlanReadyCard(){
  if(!CTPE.d){if(!CTPE.err)setTimeout(ctPELoad,0);return "";}
  var M=ctPEModel();if(!M)return "";
  var f=function(n){return "$"+Math.round(n).toLocaleString();};
  var mu="font-size:12.5px;color:#646A73";
  var dd=SPQ_FREQ[(typeof spqDefaultFreq==="function"&&spqDefaultFreq())||"weeks"]||SPQ_FREQ.weeks;
  var offer=M.credit?f(M.credit)+" off a "+f(M.minS)+"+ visit":"A friendly note (your average ticket is small, so no discount)";
  var row=function(a,b){return '<div style="display:flex;justify-content:space-between;gap:12px;padding:5px 0;font-size:13.5px;color:#0F1115;border-top:1px solid #F0F1F3"><span style="color:#646A73">'+a+'</span><span style="text-align:right">'+b+'</span></div>';};
  return '<div class="dc" style="padding:22px 24px;margin-bottom:16px;border:1px solid rgba(11,98,214,.22)">'
    +'<div style="font:800 22px/1.2 Nunito,sans-serif;color:#0F1115">Your win-back plan is ready</div>'
    +'<div style="font-size:14px;color:#3B3F46;line-height:1.6;margin:6px 0 14px">We looked at your customers and found <b>'+M.D+' slipping away</b>'
    +(M.W?', <b>'+M.W+'</b> of them regulars worth winning back. They used to spend about <b>'+f(M.yr)+' a year</b> with you.':'.')+'</div>'
    +'<div style="font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#8A9099;margin-bottom:4px">What Clicktide will do</div>'
    +row("After "+dd[0]+" days away","A friendly email"+(M.credit?" with your offer":""))
    +row("After "+dd[1]+" days away","A postcard in your brand colors")
    +row("After "+dd[2]+" days away","A branded gift, only if you approve it")
    +row("Offer",offer)
    +row("Stops","The moment they come back")
    +'<div style="background:rgba(34,197,94,.10);border-radius:12px;padding:12px 14px;margin:14px 0 10px"><div style="font-size:12px;color:#1E874F">Expected from this first round</div>'
    +'<div style="font:800 17px/1.3 Nunito,sans-serif;color:#14532D">About '+M.back+' customer'+(M.back===1?'':'s')+' back · about '+f(M.profit)+' extra profit</div>'
    +'<div style="font-size:11.5px;color:#1E874F;margin-top:3px">Counts only customers who likely wouldn’t have come back on their own. An estimate, not a promise.</div></div>'
    +'<div style="'+mu+';line-height:1.6">Estimated cost: about '+M.cards+' postcards ('+f(M.cardCost)+')'+(M.cred?', plus about '+f(M.cred)+' in offers, only when customers come back and spend':'')+'. Gifts only when you approve each one.'+(M.R<M.D?' '+(M.D-M.R)+' of them have no email or text consent, so they get a postcard only if we have their address.':'')+'</div>'
    +'<div style="display:flex;gap:10px;margin-top:16px;flex-wrap:wrap"><button class="btn btn-gold" style="flex:1;min-width:180px;padding:12px 18px;font-size:14px" onclick="ctPlanReadyStart(this)">Start my plan</button>'
    +'<button class="btn btn-ghost" style="flex:1;min-width:160px;padding:12px 18px;font-size:14px" onclick="window._ctPlanCustomize=true;SPQ.step=0;dLoad()">Customize it</button></div>'
    +'<div style="'+mu+';text-align:center;margin-top:8px">Nothing is sent until you tap Start.</div></div>';
}
function ctPlanReadyStart(btn){
  var M=ctPEModel();if(!M)return;
  SPQ.goals=["winback"];SPQ.freq=(typeof spqDefaultFreq==="function"&&spqDefaultFreq())||"weeks";
  SPQ.channels=["email","postcard","gift"];SPQ.tone="casual";
  if(M.credit){SPQ.offers=["dollars"];SPQ.dollars=M.credit;SPQ.minSpend=M.minS;}else{SPQ.offers=["none"];}
  return spInstall(null,btn);
}
'''
s = s.replace("function spPlanCard(c){", JS + "function spPlanCard(c){", 1)
old = "  if(!mine.length||window._spShowQuiz)return spQuestion();"
if s.count(old) != 1:
    sys.exit("spPlanCard body anchor not found")
s = s.replace(old, "  if(!mine.length&&!window._spShowQuiz&&!window._ctPlanCustomize){var _rc=ctPlanReadyCard();if(_rc)return _rc;}\n" + old, 1)
open(path, "w", encoding="utf-8").write(s)
print("patched")
