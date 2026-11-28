#!/usr/bin/env python3
"""Droplist boards for the rest of the customer dashboard (2026-11-28, owner: "Yes, do the rest").

Builds on site-patches/droplist_dashboard_patch.py (top bar + Overview board), which must be applied first.
After each page renders, its existing cards are moved (never re-created, so ids, inputs and
handlers keep working) into a Droplist-style board of titled columns:
  Campaigns     Win-back | Welcome & extras | Paused | Add more
  Shipments     In progress | On the way | Delivered
  Customers     Needs attention (narrow) | All customers (table)
  Intelligence  Overview (narrow) | All customers (table)
  Offers        In the store | On your website | Check a code
  Gifts         Your products | In your campaigns | Recently sent
  Wallet        Balance | Transactions
  Settings      You & your business | Plan, alerts & texting | Connections
Design Studio, Email Studio and Support keep their full-width workspace.
A page that re-renders itself is put back on its board by a small MutationObserver on #dC.

PREVIEW ONLY (outputs/droplist-site/index.html, the unreleased redesign).
Usage: droplist_pages_patch.py <index.html>   (idempotent; exits if an anchor moved)
"""
import sys, pathlib

MARK = "/* ct-droplist-pages */"

CSS = MARK + """
.dl-board.dl-b2{grid-template-columns:repeat(2,minmax(0,1fr))}
.dl-board.dl-b3{grid-template-columns:repeat(3,minmax(0,1fr))}
.dl-board.dl-bside{grid-template-columns:300px minmax(0,1fr)}
.dl-top{margin-bottom:14px}
.dl-top:empty{display:none}
.dl-board:not(.dl-bside) .dl-col [style*="grid-template-columns"],.dl-bside .dl-col:first-child [style*="grid-template-columns"]{grid-template-columns:1fr!important}
.dl-col .dc{overflow:hidden}
.dl-board:not(.dl-bside) .dl-col .dc>div[style*="display:flex"]{flex-wrap:wrap}
.dl-stack{display:flex!important;flex-direction:column!important;align-items:stretch!important;gap:8px!important}
.dl-stack>*{width:100%!important;justify-content:center}
.dl-grey .dc>.dl-lab,.dl-grey .dct,.dl-grey .dl-pill{background:#F1F1F4;color:#55585F}
.dl-sec{font-size:11.5px;font-weight:700;letter-spacing:.04em;color:#8A8D94;margin:14px 4px 8px;text-transform:uppercase}
.dl-col>.dl-sec:first-of-type{margin-top:2px}
.dl-count{font-size:12px;font-weight:600;color:#8A8D94;margin-left:6px}
@media(max-width:1280px){
  .dl-board.dl-b3{grid-template-columns:repeat(2,minmax(0,1fr))}
  .dl-board.dl-bside{grid-template-columns:250px minmax(0,1fr)}
  .dl-board.dl-bside .dl-col{border-bottom:0}
  .dl-board.dl-bside .dl-col:first-child{border-right:1px solid #EEEEF1}
  .dl-board.dl-b2 .dl-col{border-bottom:0}
  .dl-board.dl-b2 .dl-col:first-child{border-right:1px solid #EEEEF1}
}
@media(max-width:900px){
  .dl-board.dl-b2,.dl-board.dl-b3,.dl-board.dl-bside{grid-template-columns:1fr}
  .dl-board.dl-bside .dl-col:first-child,.dl-board.dl-b2 .dl-col:first-child{border-right:0;border-bottom:1px solid #EEEEF1}
}
"""

JS = MARK + r"""
// ---- Droplist boards for every dashboard page (moves the page's own nodes into columns) ----
function ctDlCase(root){
  [].slice.call(root.querySelectorAll(".dl-col .dc>div:first-child:not(.dch)")).forEach(function(p){
    if(p.children.length>1||p.querySelector("button,input,select,textarea,a"))return;
    var s=String(p.textContent||"").replace(/\s+/g," ").trim();
    if(!s||s.length>=60)return;
    p.classList.add("dl-lab");
    if(s===s.toUpperCase()&&/[A-Z]/.test(s))p.textContent=s.charAt(0)+s.slice(1).toLowerCase();
  });
}
function ctDlColEl(c){
  var col=document.createElement("div");col.className="dl-col "+(c.tone||"dl-blue");
  var nodes=(c.nodes||[]).filter(Boolean);
  col.innerHTML='<div class="dl-colh"><span class="dl-colt">'+c.t+(c.count!=null?'<span class="dl-count">'+c.count+'</span>':"")+'</span>'+(c.plus?'<button title="'+(c.plusTitle||"Add")+'" onclick="'+c.plus+'">+</button>':"")+'</div>';
  if(!nodes.length){var e=document.createElement("div");e.className="dl-empty";e.textContent=c.empty||"Nothing here yet.";col.appendChild(e);}
  nodes.forEach(function(n){col.appendChild(n);});
  return col;
}
// cols: [{t, tone, nodes, rest, plus, empty, count}] - a column with rest:true also gets every node
// no other column claimed (in page order); otherwise unclaimed nodes stay on top, full width.
function ctDlBuild(el,cls,cols){
  var kids=[].slice.call(el.children);
  var used=[];cols.forEach(function(c){(c.nodes||[]).forEach(function(n){if(n)used.push(n);});});
  var restCol=cols.filter(function(c){return c.rest;})[0];
  var top=document.createElement("div");top.className="dl-top";
  var rest=[];
  kids.forEach(function(k){if(used.indexOf(k)>=0)return;if(restCol)rest.push(k);else top.appendChild(k);});
  if(restCol)restCol.nodes=(restCol.nodes||[]).concat(rest);
  var board=document.createElement("div");board.className="dl-board "+cls;
  cols.forEach(function(c){board.appendChild(ctDlColEl(c));});
  el.innerHTML="";
  if(top.children.length)el.appendChild(top);
  el.appendChild(board);
  ctDlCase(board);
}
function ctDlTxt(n){return String((n&&n.textContent)||"").replace(/\s+/g," ").toLowerCase();}
function ctDlFind(kids,re){for(var i=0;i<kids.length;i++){if(re.test(ctDlTxt(kids[i])))return kids[i];}return null;}
function ctDlKids(el){return [].slice.call(el.children);}
var CT_DL_PAGES={
  campaigns:function(el){
    var k=ctDlKids(el),cards=k.filter(function(n){return n.classList.contains("dc");});
    if(!cards.length&&!ctDlFind(k,/more campaigns/))return false;
    var more=ctDlFind(k,/more campaigns & options|more campaigns/);
    var wb=[],wel=[],pz=[];
    cards.forEach(function(c){var t=ctDlTxt(c);if(/paused/.test(t)&&!/● active/.test(t))pz.push(c);else if(/inactive|win-back|winback|drifting|at risk|lapsed|playbook/.test(t))wb.push(c);else wel.push(c);});
    ctDlBuild(el,"",[
      {t:"Win-back",tone:"dl-blue",nodes:wb,count:wb.length,empty:"No win-back campaigns yet."},
      {t:"Welcome & extras",tone:"dl-green",nodes:wel,count:wel.length,empty:"No welcome or milestone campaigns yet."},
      {t:"Paused",tone:"dl-orange",nodes:pz,count:pz.length,empty:"Nothing paused."},
      {t:"Add more",tone:"dl-grey",nodes:[more],plus:"oCM()",plusTitle:"New campaign",empty:"Use + to start a new campaign."}
    ]);
  },
  shipments:function(el){
    var k=ctDlKids(el),cards=k.filter(function(n){return n.classList.contains("dc");});
    if(!cards.length)return false;
    var prog=[],way=[],done=[];
    cards.forEach(function(c){var t=ctDlTxt(c);if(/delivered/.test(t)&&!/in progress|in production|shipped(?! .*delivered)/.test(t.replace(/delivered.*$/,"")))done.push(c);else if(/shipped|in transit|on the way|out for delivery/.test(t)&&!/in progress|in production/.test(t))way.push(c);else prog.push(c);});
    ctDlBuild(el,"dl-b3",[
      {t:"In progress",tone:"dl-orange",nodes:prog,count:prog.length,empty:"Nothing being made right now."},
      {t:"On the way",tone:"dl-blue",nodes:way,count:way.length,empty:"Nothing on the way."},
      {t:"Delivered",tone:"dl-green",nodes:done,count:done.length,empty:"Nothing delivered yet."}
    ]);
  },
  customers:function(el){
    var k=ctDlKids(el);if(!k.some(function(n){return n.classList.contains("dc");}))return false;
    var att=ctDlFind(k,/needs attention/),act=null;
    for(var i=0;i<k.length;i++){if(/add customer/.test(ctDlTxt(k[i]))&&/send a gift/.test(ctDlTxt(k[i]))){act=k[i];break;}}
    if(act)act.classList.add("dl-stack");
    ctDlBuild(el,"dl-bside",[
      {t:"Needs attention",tone:"dl-red",nodes:[att,act]},
      {t:"All customers",tone:"dl-blue",nodes:[],rest:true}
    ]);
  },
  intel:function(el){
    var k=ctDlKids(el);if(!k.some(function(n){return n.classList.contains("dc");}))return false;
    var sum=ctDlFind(k,/healthy.*drifting|historical spend/),sort=ctDlFind(k,/^\s*sort|most urgent first/);
    ctDlBuild(el,"dl-bside",[
      {t:"At a glance",tone:"dl-green",nodes:[sum,sort]},
      {t:"All customers",tone:"dl-blue",nodes:[],rest:true}
    ]);
  },
  offers:function(el){
    var k=ctDlKids(el);
    var store=ctDlFind(k,/^\s*in-store codes/),web=ctDlFind(k,/^\s*website codes/),check=ctDlFind(k,/^\s*check a code/);
    if(!store&&!web)return false;
    ctDlBuild(el,"dl-b3",[
      {t:"In the store",tone:"dl-orange",nodes:[store]},
      {t:"On your website",tone:"dl-blue",nodes:[web]},
      {t:"Check a code",tone:"dl-green",nodes:[check]}
    ]);
  },
  gifts:function(el){
    var k=ctDlKids(el);
    var mine=ctDlFind(k,/^\s*your branded products/),camp=ctDlFind(k,/^\s*in your campaigns/),sent=ctDlFind(k,/^\s*recently sent/);
    if(!mine&&!camp&&!sent)return false;
    ctDlBuild(el,"dl-b3",[
      {t:"Your products",tone:"dl-orange",nodes:[mine],plus:"dGo('studio')",plusTitle:"Design a gift"},
      {t:"In your campaigns",tone:"dl-blue",nodes:[camp]},
      {t:"Recently sent",tone:"dl-green",nodes:[sent],empty:"No gifts sent yet."}
    ]);
  },
  wallet:function(el){
    var k=ctDlKids(el);
    var bal=k.filter(function(n){return /wallet|balance|billed through shopify|usage/.test(ctDlTxt(n))&&!/^\s*transactions/.test(ctDlTxt(n));})[0]||null;
    var tx=ctDlFind(k,/^\s*transactions/);
    if(!bal&&!tx)return false;
    ctDlBuild(el,"dl-b2",[
      {t:"Balance",tone:"dl-green",nodes:[bal]},
      {t:"Transactions",tone:"dl-blue",nodes:[tx],empty:"No transactions yet."}
    ]);
  },
  settings:function(el){
    var k=ctDlKids(el);if(k.length<4)return false;
    // Group each section label with the cards under it, then place groups by topic.
    var groups=[],cur=null;
    k.forEach(function(n){
      var lt=String(n.textContent||"").replace(/\s+/g," ").trim();
      var isLabel=!n.className&&n.children.length===0&&lt.length>0&&lt.length<40;
      if(isLabel||!cur){cur={label:isLabel?n:null,nodes:[]};groups.push(cur);if(isLabel)return;}
      cur.nodes.push(n);
    });
    var c1=[],c2=[],c3=[];
    groups.forEach(function(g){
      var key=ctDlTxt(g.label)+" "+g.nodes.map(ctDlTxt).join(" ").slice(0,200);
      var dest=/personal contact|business contact|your name|business name/.test(key)?c1:/pos|e-commerce|integration|connect|fulfillment/.test(key)?c3:c2;
      if(g.label){g.label.className="dl-sec";g.label.textContent=String(g.label.textContent||"").trim();}
      if(g.label)dest.push(g.label);
      g.nodes.forEach(function(n){dest.push(n);});
    });
    ctDlBuild(el,"dl-b3",[
      {t:"You & your business",tone:"dl-blue",nodes:c1},
      {t:"Plan, alerts & texting",tone:"dl-green",nodes:c2},
      {t:"Connections",tone:"dl-orange",nodes:c3}
    ]);
  }
};
function ctDlLayout(){
  var el=document.getElementById("dC");if(!el)return;
  ctDlWatch(el);
  if(dpg==="overview"){ctDlBoard();ctDlCase(el);return;}
  var f=CT_DL_PAGES[dpg];if(!f)return;
  if(el.querySelector(":scope>.dl-board"))return;
  if(el.children.length<2)return; // still loading
  el.__dlBusy=1;
  try{f(el);}finally{el.__dlBusy=0;}
}
// A page that re-renders itself (filters, tabs) is put back on its board.
function ctDlWatch(el){
  if(el.__dlObs)return;
  el.__dlObs=new MutationObserver(function(){
    if(el.__dlBusy||el.querySelector(":scope>.dl-board"))return;
    clearTimeout(el.__dlT);el.__dlT=setTimeout(function(){try{ctDlLayout();}catch(e){console.error("droplist board",e);}},40);
  });
  el.__dlObs.observe(el,{childList:true});
}
"""

WRAP_OLD = 'try{ctDlBoard();}catch(e){console.error("droplist board",e);}'
WRAP_NEW = 'try{ctDlLayout();}catch(e){console.error("droplist board",e);}'
JS_AFTER = "function ctDlClose(){"
# The first patch styled every card's first child as a pill and squashed every grid in a column.
# Narrow both: pills only on .dl-lab (short labels), single-column grids only in narrow columns.
OLD_CSS_FIXES = [
    ('.dl-col .dc [style*="grid-template-columns"]{grid-template-columns:1fr!important;gap:8px!important}',
     '.dl-board:not(.dl-bside) .dl-col .dc [style*="grid-template-columns"],.dl-bside .dl-col:first-child .dc [style*="grid-template-columns"]{grid-template-columns:1fr!important;gap:8px!important}'),
    ('.dl-col .dc>div:first-child:not(.dch){', '.dl-col .dc>.dl-lab{'),
    ('.dl-blue .dc>div:first-child:not(.dch),', '.dl-blue .dc>.dl-lab,'),
    ('.dl-red .dc>div:first-child:not(.dch),', '.dl-red .dc>.dl-lab,'),
    ('.dl-green .dc>div:first-child:not(.dch),', '.dl-green .dc>.dl-lab,'),
    ('.dl-orange .dc>div:first-child:not(.dch),', '.dl-orange .dc>.dl-lab,'),
]
CSS_BEFORE = "@media(max-width:1280px){.dl-board{grid-template-columns:repeat(2,minmax(0,1fr))}"


def main(path: str) -> None:
    p = pathlib.Path(path)
    s = p.read_text(encoding="utf-8")
    if MARK in s:
        print(f"{path}: already patched")
        return
    if "ct-droplist-dashboard" not in s:
        sys.exit(f"{path}: apply droplist_dashboard_patch.py first")
    for a in (WRAP_OLD, JS_AFTER, CSS_BEFORE):
        if s.count(a) != 1:
            sys.exit(f"{path}: expected 1 of {a[:50]!r}, found {s.count(a)} - nothing written")
    for a, _ in OLD_CSS_FIXES:
        if s.count(a) != 1:
            sys.exit(f"{path}: expected 1 of {a[:50]!r}, found {s.count(a)} - nothing written")
    for a, b in OLD_CSS_FIXES:
        s = s.replace(a, b)
    s = s.replace(WRAP_OLD, WRAP_NEW)
    s = s.replace(JS_AFTER, JS + JS_AFTER)
    s = s.replace(CSS_BEFORE, CSS + CSS_BEFORE)
    p.write_text(s, encoding="utf-8")
    print(f"{path}: patched")


if __name__ == "__main__":
    main(sys.argv[1])
