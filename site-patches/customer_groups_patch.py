#!/usr/bin/env python3
"""Customers page organized into 7 groups (PREVIEW, 2026-11-29). Needs calm_overview_patch (ctCalmOn).
Owner: "we should organize customers better" -> "Yes, build it".

Every customer is in exactly ONE group (from RPC clicktide_customer_groups, server-side, scales like
clicktide_customers): Best regulars, Regulars, New, Slipping, At risk, Came back, Gone.
- One bar of all customers by group; tap a group (or its pill) to list just those.
- Can't reach / No address / Unhappy are small flags (and filters), not groups.
- Each row: name + flags · group · last visit ("18 days ago · usually every 18") · spent · + Visit · Gift.
- Removed here: the score number, "counts as drifting after N days", the Action column, the duplicate
  "Needs attention" boxes. Customer Intelligence is folded in (menu entry removed on the preview).
Old page: add ?calm=0. Idempotent (MARK). Usage: python3 site-patches/customer_groups_patch.py <index.html>
"""
import sys

MARK = "/*ct-customer-groups*/"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)
if "/*ct-calm-overview*/" not in s:
    sys.exit("missing prerequisite: calm_overview_patch")


def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"anchor found {n} times: {old[:90]}")
    s = s.replace(old, new)


# 1) The Customers page draws the groups view.
rep('if(!window._cuFilter)window._cuFilter="all";',
    'if(typeof grOn==="function"&&grOn()){await grLoad(el,true);}else{if(!window._cuFilter)window._cuFilter="all";')
rep('await cuLoad(el,true);\n    }\n    else if(dpg==="wallet"){',
    'await cuLoad(el,true);}\n    }\n    else if(dpg==="wallet"){')

# 2) Old refreshes (after + Visit, fixing a contact...) redraw the groups view instead.
rep('async function cuLoad(el,reset){\n  var q=window._cuQ;if(!q)return;',
    'async function cuLoad(el,reset){\n  if(typeof grOn==="function"&&grOn()&&document.getElementById("grList"))return grLoad(null,true);\n  var q=window._cuQ;if(!q)return;')

# 3) The Droplist column board leaves this page alone.
rep('var f=CT_DL_PAGES[dpg];if(!f)return;', 'if(el.querySelector(".ct-grp"))return;var f=CT_DL_PAGES[dpg];if(!f)return;')

# 4) Customer Intelligence folds into Customers (menu entry gone on the preview).
rep(',{id:"intel",i:"",l:"Customer Intelligence"}', '')

# 5) Demo answers for the new call.
rep('if(fn==="clicktide_customers")return demoCustomersResponse(body||{});',
    'if(fn==="clicktide_customer_groups")return grDemo(body||{});\n  if(fn==="clicktide_customers")return demoCustomersResponse(body||{});')

# 6) The code (before the old Customers helpers).
rep('function cuActions(){', MARK + r'''
function grOn(){return typeof ctCalmOn!=="function"||ctCalmOn();}
var GR_G=[
 ["best","Best regulars","#0E7A2B","Top 20% by spending, coming on their usual rhythm"],
 ["regular","Regulars","#5CC46B","Coming on their usual rhythm"],
 ["new","New","#7C8DB5","First 1 or 2 visits"],
 ["slipping","Slipping","#E0A100","Late for their own rhythm"],
 ["at_risk","At risk","#D03B3B","Well past their rhythm"],
 ["came_back","Came back","#0B62D6","Back after slipping away"],
 ["gone","Gone","#9AA0A6","Away 6+ months; Clicktide has stopped sending"]];
function grMeta(k){for(var i=0;i<GR_G.length;i++)if(GR_G[i][0]===k)return GR_G[i];return ["all","All","#0F1115",""];}
function grE(v){return (typeof giftEsc==="function")?giftEsc(v):String(v==null?"":v);}
async function grLoad(el,reset){
 var q=window._grQ||(window._grQ={group:"all",q:"",limit:50,offset:0});
 var si=document.getElementById("grSearch");if(si)q.q=(si.value||"").trim();
 if(reset){q.offset=0;window._cuRows=[];}else{q.offset=(window._cuRows||[]).length;}
 var seq=(window._grSeq=(window._grSeq||0)+1);
 var d=await db.rpc("clicktide_customer_groups",{p_group:q.group,p_q:q.q||"",p_limit:q.limit,p_offset:q.offset},(S&&S.token)||null).catch(function(){return null;});
 if(seq!==window._grSeq)return;
 var root=el||document.getElementById("dC");
 if(el||!document.getElementById("grList")){
  if(!d||d.error){root.innerHTML='<div class="ct-grp">'+cuActions()+'<div class="empty"><div style="font-size:14px;font-weight:700;color:#B42318;margin-bottom:6px">Couldn\'t load customers</div><button class="btn btn-ghost" onclick="dLoad()">Try again</button></div></div>';return;}
  if(d.groups&&d.groups.all===0&&!q.q){root.innerHTML='<div class="ct-grp">'+cuActions()+'<div class="empty"><div style="font-size:15px;font-weight:700;margin-bottom:5px">No customers yet</div><div style="font-size:13px;color:#3A3F47">Connect your sales system or add a customer.</div></div></div>';return;}
  root.innerHTML='<div class="ct-grp">'+cuActions()+'<div id="grTop"></div>'
   +'<input id="grSearch" value="'+grE(q.q||"")+'" oninput="grSearchSoon()" placeholder="Search name, email or phone" aria-label="Search customers" style="width:100%;box-sizing:border-box;padding:11px 14px;border:1px solid #E7E8EB;border-radius:12px;font:inherit;font-size:14px;margin:4px 0 12px">'
   +'<div class="dc" style="padding:0;overflow-x:auto" id="grList"></div></div>';
 }
 if(!d||d.error)return;
 window._grData=d;
 var rows=Array.isArray(d.rows)?d.rows:[];
 window._cuRows=reset?rows:(window._cuRows||[]).concat(rows);
 grTop();grList();
}
function grTop(){
 var box=document.getElementById("grTop");if(!box)return;
 var g=(window._grData&&window._grData.groups)||{},cur=(window._grQ||{}).group||"all",all=Number(g.all)||0;
 var bar=GR_G.map(function(m){var n=Number(g[m[0]])||0;if(!n)return "";return '<button type="button" onclick="grSet(\''+m[0]+'\')" title="'+m[1]+': '+n+'" aria-label="'+m[1]+': '+n+'" style="flex:'+n+' 1 0;min-width:6px;border:0;padding:0;cursor:pointer;background:'+m[2]+';opacity:'+(cur==="all"||cur===m[0]?1:.35)+'"></button>';}).join("");
 var pill=function(k,label,n,col){var on=cur===k;return '<button type="button" onclick="grSet(\''+k+'\')" aria-pressed="'+on+'" style="display:inline-flex;align-items:center;gap:7px;padding:7px 12px;border-radius:999px;cursor:pointer;font:inherit;font-size:13px;color:'+(on?'#fff':'#0F1115')+';background:'+(on?'#0F1115':'#fff')+';border:1px solid '+(on?'#0F1115':'#E7E8EB')+'">'+(col?'<span style="width:9px;height:9px;border-radius:50%;background:'+col+'"></span>':'')+label+' <b>'+Number(n||0).toLocaleString()+'</b></button>';};
 var flag=function(k,label,n){if(!n&&cur!==k)return "";var on=cur===k;return '<a href="#" onclick="grSet(\''+k+'\');return false" style="color:'+(on?'#0F1115':'#3A3F47')+';font-weight:'+(on?700:500)+'">'+label+' '+Number(n||0).toLocaleString()+'</a>';};
 var flags=[flag("cant_reach","Can’t reach",g.cant_reach),flag("no_address","No address",g.no_address),flag("unhappy","Unhappy",g.unhappy)].filter(Boolean).join(" · ");
 box.innerHTML='<div style="padding:20px 22px;border-radius:20px;background:#F6F7F9;margin-bottom:12px">'
  +'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;flex-wrap:wrap;margin-bottom:10px"><div style="font:800 18px/1.2 Nunito,sans-serif;color:#0F1115">'+all.toLocaleString()+' customer'+(all===1?'':'s')+'</div>'
  +(cur!=="all"?'<a href="#" onclick="grSet(\'all\');return false" style="font-size:13px;color:#0F1115;font-weight:700">Show everyone</a>':'')+'</div>'
  +'<div style="display:flex;gap:2px;height:14px;border-radius:5px;overflow:hidden;margin-bottom:14px">'+bar+'</div>'
  +'<div style="display:flex;gap:6px;flex-wrap:wrap">'+pill("all","All",all,"")+GR_G.map(function(m){return pill(m[0],m[1],g[m[0]],m[2]);}).join("")+'</div>'
  +(cur!=="all"&&grMeta(cur)[3]?'<div style="font-size:13px;color:#3A3F47;margin-top:10px">'+grMeta(cur)[3]+'.</div>':'')
  +(flags?'<div style="font-size:12.5px;margin-top:10px">'+flags+'</div>':'')
  +'</div>';
}
function grAgo(c){
 var d=c.days_since;if(d==null)return c.visits?"":"No visits yet";
 var a=d<=0?"Today":d===1?"Yesterday":d<60?d+" days ago":Math.round(d/30)+" months ago";
 return a+(c.usual_days?' · usually every '+c.usual_days+' days':'');
}
function grRow(c){
 var m=grMeta(c.group),fl=[];
 if(c.cant_reach)fl.push('<a href="#" onclick="oFixContact(\''+grE(c.id)+'\');return false" style="color:#B42318;font-weight:700">Can’t reach</a>');
 else if(c.no_address)fl.push('<a href="#" onclick="oFixContact(\''+grE(c.id)+'\');return false" style="color:#3A3F47">No address</a>');
 if(c.unhappy)fl.push('<span style="color:#B42318">Unhappy</span>');
 return '<div style="display:grid;grid-template-columns:minmax(150px,1.6fr) 120px minmax(160px,1.5fr) 80px 120px;gap:10px;align-items:center;min-width:660px;padding:12px 16px;border-bottom:1px solid #EEF0F2">'
  +'<div style="min-width:0"><div style="font-weight:700;font-size:14px;color:#0F1115;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">'+grE(c.name||"Customer")+'</div>'+(fl.length?'<div style="font-size:12px;margin-top:2px">'+fl.join(" · ")+'</div>':'')+'</div>'
  +'<div><span style="display:inline-flex;align-items:center;gap:6px;font-size:12.5px;color:#0F1115"><span style="width:8px;height:8px;border-radius:50%;background:'+m[2]+'"></span>'+m[1]+'</span></div>'
  +'<div style="font-size:13px;color:#3A3F47">'+grAgo(c)+'</div>'
  +'<div style="font-size:13.5px;font-weight:700;color:#0F1115">$'+Math.round(Number(c.total_spent)||0).toLocaleString()+'</div>'
  +'<div style="display:flex;gap:6px;justify-content:flex-end"><button class="btn btn-ghost" style="padding:6px 10px;font-size:12px" onclick="logVisit('+Number(c.id)+','+(Number(c.visits)||0)+','+(Number(c.total_spent)||0)+')">+ Visit</button><button class="btn btn-ghost" style="padding:6px 10px;font-size:12px" data-cid="'+grE(c.id)+'" onclick="oGiftNow(this.dataset.cid)">Gift</button></div>'
  +'</div>';
}
function grList(){
 var box=document.getElementById("grList");if(!box)return;
 var d=window._grData||{},rows=window._cuRows||[],total=Number(d.total)||0,q=window._grQ||{};
 var head='<div style="display:grid;grid-template-columns:minmax(150px,1.6fr) 120px minmax(160px,1.5fr) 80px 120px;gap:10px;min-width:660px;padding:10px 16px;border-bottom:1px solid #E7E8EB;font-size:11.5px;font-weight:700;color:#3A3F47"><div>Name</div><div>Group</div><div>Last visit</div><div>Spent</div><div></div></div>';
 var body=total===0?'<div style="padding:26px;text-align:center;font-size:13.5px;color:#3A3F47">No one here'+(q.q?' matches that search':' right now')+'.</div>':rows.map(grRow).join("");
 var more=rows.length<total?'<div style="padding:12px;text-align:center"><button class="btn btn-ghost" style="font-size:12.5px" onclick="grLoad(null,false)">Show more ('+(total-rows.length).toLocaleString()+' left)</button></div>':'';
 box.innerHTML=head+body+more;
}
function grSet(k){var q=window._grQ||(window._grQ={group:"all",q:"",limit:50,offset:0});q.group=k;grLoad(null,true);}
function grSearchSoon(){clearTimeout(window._grT);window._grT=setTimeout(function(){grLoad(null,true);},300);}
// Demo: the same groups from the demo customers (rhythm from each one's own visit gap).
function grDemo(b){
 var all=DEMO_DATA.customers.slice(),back=((DEMO_DATA.winback||{}).names)||[],churn=parseInt(localStorage.getItem("ct_churn"))||60;
 var days=function(t){return t?Math.floor((Date.now()-Date.parse(t))/864e5):null;};
 var rows=all.map(function(c){
  var v=Number(c.visits||c.order_count||0),ds=days(c.last_visit_at||c.last_order_at),df=days(c.first_order_at);
  var gap=(v>=2&&df!=null&&ds!=null&&df>ds)?Math.round((df-ds)/(v-1)):null,eff=(typeof effChurn==="function")?effChurn(c,churn):churn;
  var spend=Number(c.total_spent)||0,yv=(spend/Math.max(v,1))*(365/Math.max(gap||30,7));
  var reach=c.reach||"ok";
  return {id:c.id,name:c.name,email:c.email,phone:c.phone,address:c.address,city:c.city,state:c.state,zip:c.zip,visits:v,total_spent:spend,
   last_visit_at:c.last_visit_at||c.last_order_at,days_since:ds,usual_days:gap,_yv:yv,_drift:ds!=null&&ds>=eff,_risk:ds!=null&&ds>=2*eff,
   _new:v===0||(v<=2&&df!=null&&df<=120),_back:back.indexOf(c.name)>=0,
   cant_reach:reach==="nocontact",no_address:reach==="noaddress"||reach==="nocontact",unhappy:(Number(c.satisfaction_score)||0)>0&&(Number(c.satisfaction_score)||0)<=2,reach:reach==="ok"?"full":reach};
 });
 var yvs=rows.filter(function(r){return r.visits>=3&&r.total_spent>0;}).map(function(r){return r._yv;}).sort(function(a,b){return a-b;});
 var top=yvs.length?yvs[Math.floor(.8*(yvs.length-1))]:null;
 rows.forEach(function(r){r.group=r._drift&&r._risk&&r.days_since>=180?"gone":r._back?"came_back":r._new?"new":r._risk?"at_risk":r._drift?"slipping":(r.visits>=3&&top!=null&&r._yv>=top)?"best":"regular";});
 var qq=String(b.p_q||"").toLowerCase().trim();
 var srch=qq?rows.filter(function(r){return (String(r.name||"")+" "+String(r.email||"")+" "+String(r.phone||"")).toLowerCase().indexOf(qq)>=0;}):rows;
 var groups={all:srch.length,cant_reach:0,no_address:0,unhappy:0};GR_G.forEach(function(m){groups[m[0]]=0;});
 srch.forEach(function(r){groups[r.group]++;if(r.cant_reach)groups.cant_reach++;if(r.no_address)groups.no_address++;if(r.unhappy)groups.unhappy++;});
 var g=b.p_group||"all";
 var m=srch.filter(function(r){return g==="all"||r.group===g||(g==="cant_reach"&&r.cant_reach)||(g==="no_address"&&r.no_address)||(g==="unhappy"&&r.unhappy);});
 m.sort(function(a,c){return c.total_spent-a.total_spent;});
 var off=Number(b.p_offset)||0,lim=Number(b.p_limit)||50;
 return {engine:"groups",groups:groups,total:m.length,rows:m.slice(off,off+lim)};
}
function cuActions(){''')

open(path, "w", encoding="utf-8").write(s)
print("patched")
