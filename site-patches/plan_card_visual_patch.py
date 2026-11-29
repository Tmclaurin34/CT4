#!/usr/bin/env python3
"""Plan-ready card: picture first, almost no reading (PREVIEW, 2026-11-29).
Needs plan_ready_real_patch.py + plan_rhythm_patch.py.

Owner: "stop much writing on the dashboard, they have to read it all; put it in a chart."
The card is now: one segmented bar of all customers (regulars slipping / newer slipping /
on schedule, status colours + legend with counts, hover titles), three big numbers
(customers back, extra profit, offer), three step icons (message -> postcard -> gift you
approve), the two buttons, and everything else behind a "Details" tap.
Also: online stores say "order" instead of "visit".
Idempotent (MARK). Usage: python3 site-patches/plan_card_visual_patch.py <index.html>
"""
import sys

MARK = "/*ct-plan-visual*/"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)
if "/*ct-plan-rhythm*/" not in s:
    sys.exit("run plan_rhythm_patch.py first")
a = s.find("function ctPlanReadyCard(){")
b = s.find("function ctPlanReadyStart(btn){")
if a < 0 or b < 0 or b < a:
    sys.exit("card function not found")

NEW = r'''function ctPlanReadyCard(){ /*ct-plan-visual*/
  if(!CTPE.d){if(!CTPE.err)setTimeout(ctPELoad,0);return "";}
  var M=ctPEModel();if(!M)return "";
  var d=CTPE.d,tot=Math.max(Number(d.total)||0,M.D),low=Math.max(0,M.D-M.W),ok=Math.max(0,tot-M.D);
  var web=(typeof spqKind==="function"&&spqKind()==="web");
  var f=function(n){return "$"+Math.round(n).toLocaleString();};
  var segs=[[M.W,"#d03b3b","Regulars slipping"],[low,"#ec835a","Newer, slipping"],[ok,"#0ca30c","On schedule"]].filter(function(x){return x[0]>0;});
  var bar='<div style="display:flex;gap:2px;height:16px;margin:14px 0 8px">'+segs.map(function(x){var pct=Math.round(x[0]/tot*100);return '<div title="'+x[0].toLocaleString()+' '+x[2].toLowerCase()+' ('+pct+'%)" style="flex:'+x[0]+';min-width:6px;background:'+x[1]+';border-radius:4px"></div>';}).join("")+'</div>';
  var legend='<div style="display:flex;gap:14px;flex-wrap:wrap;font-size:13px;color:#0F1115">'+segs.map(function(x){return '<span style="display:inline-flex;align-items:center;gap:6px"><span style="width:10px;height:10px;border-radius:3px;background:'+x[1]+'"></span><b>'+x[0].toLocaleString()+'</b> '+x[2]+'</span>';}).join("")+'</div>';
  var tile=function(big,small,green){return '<div style="flex:1;min-width:96px;background:#F6F7F9;border-radius:14px;padding:12px 14px"><div style="font:800 22px/1.1 Nunito,sans-serif;color:'+(green?'#1E874F':'#0F1115')+'">'+big+'</div><div style="font-size:12px;color:#646A73;margin-top:3px">'+small+'</div></div>';};
  var tiles='<div style="display:flex;gap:8px;flex-wrap:wrap;margin:16px 0 12px">'+tile("+"+M.back,"customers back",true)+tile("+"+f(M.profit),"extra profit",true)+tile(M.credit?f(M.credit)+" off":"Thank-you",M.credit?(web?"orders":"visits")+" of "+f(M.minS)+"+":"no discount needed",false)+'</div>';
  var ic=function(n){return (typeof gI==="function")?gI(n,18,"#0F1115"):"";};
  var step=function(icon,label){return '<span style="display:inline-flex;align-items:center;gap:6px;font-size:13px;font-weight:600;color:#0F1115">'+ic(icon)+label+'</span>';};
  var arrow='<span style="color:#B4B8BF">&rarr;</span>';
  var steps='<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">'+step("mail","Message")+arrow+step("card","Postcard")+arrow+step("gift","Gift <span style=\"font-weight:500;color:#646A73\">(you approve)</span>")+'</div>';
  var det='<div id="ctPRDet" style="display:none;margin-top:12px;font-size:12.5px;color:#646A73;line-height:1.6">'
    +'Each step is timed to that customer’s own '+(web?'ordering':'visit')+' rhythm and stops the moment they come back. '
    +'Estimated cost: about '+M.cards+' postcards ('+f(M.cardCost)+')'+(M.cred?' and about '+f(M.cred)+' in offers, only when customers return':'')+'. '
    +'They used to spend about '+f(M.yr)+' a year with you. Profit counts only customers who likely wouldn’t have come back anyway, so it’s an estimate, not a promise.'
    +(M.R<M.D?' '+(M.D-M.R)+' have no email or text consent, so they only get a postcard if we have their address.':'')+'</div>';
  return '<div class="dc" style="padding:20px 22px;margin-bottom:16px;border:1px solid rgba(11,98,214,.22)">'
    +'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;flex-wrap:wrap"><div style="font:800 20px/1.2 Nunito,sans-serif;color:#0F1115">Your win-back plan is ready</div>'
    +'<a href="#" onclick="var e=document.getElementById(\'ctPRDet\');if(e)e.style.display=e.style.display===\'none\'?\'block\':\'none\';return false" style="font-size:12.5px;font-weight:600;color:#0F1115">Details</a></div>'
    +bar+legend+tiles+steps+det
    +'<div style="display:flex;gap:10px;margin-top:16px;flex-wrap:wrap"><button class="btn btn-gold" style="flex:1;min-width:170px;padding:12px 18px;font-size:14px" onclick="ctPlanReadyStart(this)">Start my plan</button>'
    +'<button class="btn btn-ghost" style="flex:1;min-width:150px;padding:12px 18px;font-size:14px" onclick="window._ctPlanCustomize=true;SPQ.step=0;dLoad()">Customize</button></div>'
    +'<div style="font-size:12px;color:#646A73;text-align:center;margin-top:8px">Nothing is sent until you tap Start.</div></div>';
}
'''
s = s[:a] + NEW + s[b:]
open(path, "w", encoding="utf-8").write(s)
print("patched")
