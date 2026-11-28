#!/usr/bin/env python3
"""Customer dashboard in the Droplist app look (2026-11-28, owner: "to make it look like droplist").

Reference: the Droplist app (trydroplist.com). It has no sidebar: a slim white top bar with a
centered segmented tab switcher, a light grey board of columns, white rounded cards that open with
a small tinted label pill, and calm checklist-style rows.

What this patch does to the dashboard (data logic untouched):
  1. dash(): the left sidebar becomes a top bar (logo | segmented tabs + "More" menu | back/log out).
  2. <style id="droplist-app">: top bar, segmented tabs, grey board background, card + pill styling.
  3. Overview is laid out as a board of four columns after it renders: Your numbers, Who's drifting,
     Came back, Activity. Banners (billing, two-step nudge, plan card) stay full width on top.
Owner colour rule kept: text black, green = done/came back, red = warning/drifting, no gold text.

PREVIEW ONLY (applies to outputs/droplist-site/index.html, the unreleased redesign).
Usage: droplist_dashboard_patch.py <index.html>   (idempotent; exits if an anchor moved)
"""
import sys, pathlib

MARK = "/* ct-droplist-dashboard */"

CSS = """<style id="droplist-app">
""" + MARK + """
/* top bar instead of the sidebar */
.lt .dash{display:flex;flex-direction:column;height:100vh;overflow:hidden;background:#F4F4F6}
.lt .sb{width:auto;flex-direction:row;align-items:center;gap:14px;height:62px;flex-shrink:0;padding:0 20px;background:#FFFFFF;border-right:0;border-bottom:1px solid #E9E9ED;position:relative;z-index:60}
.lt .sb-logo{padding:0;border:0;flex-shrink:0;min-width:150px}
.lt .sb-nav{flex:1;flex-direction:row;align-items:center;justify-content:center;gap:8px;padding:0;min-width:0}
.dl-seg{display:flex;align-items:center;gap:2px;background:#EFEFF2;border-radius:12px;padding:3px}
.lt .dl-seg .ni,.lt .dl-more-btn{width:auto;gap:6px;font-size:13px;font-weight:600;color:#6F727A;padding:6px 13px;border-radius:9px;white-space:nowrap;background:transparent}
.lt .dl-seg .ni:hover,.lt .dl-more-btn:hover{color:#0F1115}
.lt .dl-seg .ni.on,.lt .dl-more-btn.on{background:#FFFFFF;color:#0F1115;box-shadow:0 1px 2px rgba(16,18,21,.08),0 0 0 1px rgba(16,18,21,.05)}
.lt .dl-seg .ni svg{display:none}
.dl-more{position:relative;display:flex}
.lt .dl-more-btn{background:#EFEFF2;border-radius:11px;padding:9px 13px}
.dl-more-btn .dl-caret{font-size:10px;opacity:.6}
.dl-menu{display:none;position:absolute;top:calc(100% + 8px);right:0;min-width:236px;background:#FFFFFF;border:1px solid #E9E9ED;border-radius:14px;box-shadow:0 14px 34px rgba(16,18,21,.13);padding:6px;z-index:120}
.dl-menu.open{display:block}
.lt .dl-menu .ni{width:100%;justify-content:flex-start;gap:10px;font-size:13.5px;font-weight:500;color:#3B3F46;padding:9px 11px;border-radius:9px}
.lt .dl-menu .ni:hover{background:#F4F4F6}
.lt .dl-menu .ni.on{background:#F1F1F4;color:#0F1115;font-weight:600}
.lt .sb-foot{border:0;padding:0;flex-direction:row;align-items:center;gap:6px;flex-shrink:0;min-width:150px;justify-content:flex-end}
.lt .sb-foot>div{display:none}
.lt .sb-foot .ni{width:auto;font-size:12.5px;padding:7px 11px;border-radius:9px}
/* page area: the grey board */
.lt .dm{flex:1;overflow:auto;padding:24px 28px 40px;background:#F4F4F6}
.lt .dm>*{max-width:1380px;margin-left:auto;margin-right:auto}
.lt .dh{margin-bottom:18px}
.lt .dt{font-size:22px}
/* cards: white, soft line, label pill on top */
.lt .dc{background:#FFFFFF;border:1px solid #E9E9ED;border-radius:14px;box-shadow:0 1px 2px rgba(16,18,21,.04);padding:16px}
.lt .sc{background:#FFFFFF;border:1px solid #E9E9ED;border-radius:14px}
.lt .dc .dct,.dl-pill{display:inline-flex;align-items:center;gap:6px;font-family:"DM Sans",system-ui,sans-serif;font-size:12.5px;font-weight:600;letter-spacing:0;text-transform:none;padding:4px 10px;border-radius:8px;background:#EEF1FD;color:#3E5BD8;margin:0}
/* Overview board */
.dl-top{display:block}
.dl-board{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:0;background:#FFFFFF;border:1px solid #E9E9ED;border-radius:18px;overflow:hidden;align-items:stretch}
.dl-col{padding:16px 14px 18px;border-right:1px solid #EEEEF1;min-width:0}
.dl-col:last-child{border-right:0}
.dl-colh{display:flex;align-items:center;justify-content:space-between;margin:2px 4px 14px}
.dl-colt{font-size:15px;font-weight:700;color:#0F1115;font-family:"DM Sans",system-ui,sans-serif}
.dl-colh button{border:0;background:transparent;color:#8A8D94;font-size:18px;line-height:1;cursor:pointer;padding:2px 6px;border-radius:6px}
.dl-colh button:hover{background:#F1F1F4;color:#0F1115}
.dl-col .dc{margin-bottom:12px;padding:14px;box-shadow:0 1px 3px rgba(16,18,21,.05)}
.dl-col .dc>div:first-child:not(.dch){display:inline-flex;align-items:center;gap:6px;font-size:12.5px!important;font-weight:600;letter-spacing:0!important;text-transform:none!important;padding:4px 10px;border-radius:8px;margin-bottom:10px}
.dl-col .dc [style*="grid-template-columns"]{grid-template-columns:1fr!important;gap:8px!important}
.dl-col .dc [style*="font-size:30px"],.dl-col .dc [style*="font-size:32px"],.dl-col .dc [style*="font-size:28px"]{font-size:21px!important;line-height:1.25!important}
.dl-col .dch{margin-bottom:10px}
.dl-col .dr{padding:9px 2px}
.dl-blue .dc>div:first-child:not(.dch),.dl-blue .dct,.dl-blue .dl-pill{background:#EEF1FD;color:#3E5BD8}
.dl-red .dc>div:first-child:not(.dch),.dl-red .dct,.dl-red .dl-pill{background:#FDECEA;color:#C23A2B}
.dl-green .dc>div:first-child:not(.dch),.dl-green .dct,.dl-green .dl-pill{background:#E7F6EE;color:#17814A}
.dl-orange .dc>div:first-child:not(.dch),.dl-orange .dct,.dl-orange .dl-pill{background:#FDEEE6;color:#C24E17}
.dl-list{display:flex;flex-direction:column;margin-top:10px}
.dl-row{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:8px 2px;border-top:1px solid #F1F1F4;font-size:13.5px;color:#3B3F46}
.dl-row:first-child{border-top:0}
.dl-row b{color:#0F1115;font-weight:700}
.dl-empty{font-size:13px;color:#8A8D94;padding:6px 4px}
@media(max-width:1280px){.dl-board{grid-template-columns:repeat(2,minmax(0,1fr))}.dl-col:nth-child(2){border-right:0}.dl-col:nth-child(-n+2){border-bottom:1px solid #EEEEF1}}
@media(max-width:900px){
  .lt .dash{height:auto;min-height:100vh;display:block;overflow:visible}
  .lt .sb{height:auto;flex-wrap:wrap;padding:10px 12px;gap:10px;position:sticky;top:0}
  .lt .sb-logo{min-width:0}
  .lt .sb-foot{min-width:0;margin-left:auto}
  .lt .sb-nav{order:3;flex-basis:100%;justify-content:flex-start;overflow-x:auto;padding-bottom:2px}
  .dl-menu{right:auto;left:0}
  .lt .dm{padding:16px 12px 32px}
  .dl-board{grid-template-columns:1fr}
  .dl-col{border-right:0;border-bottom:1px solid #EEEEF1}
}
</style>
"""

JS = MARK + r"""
// Droplist top bar: the main pages as a segmented switcher, everything else under "More".
var CT_DL_PRIMARY=["overview","customers","campaigns","offers","gifts","shipments"];
function ctDlNav(nav){
  var btn=function(n){return '<button class="ni '+(dpg===n.id?"on":"")+'" onclick="ctDlClose();dGo(\''+n.id+'\')">'+dIco(n.id)+n.l+(n.id==="support"?'<span id="supBadge" style="margin-left:auto">'+(typeof supBadge==="function"?supBadge():"")+'</span>':"")+'</button>';};
  var main=nav.filter(function(n){return CT_DL_PRIMARY.indexOf(n.id)>=0;});
  var more=nav.filter(function(n){return CT_DL_PRIMARY.indexOf(n.id)<0;});
  var cur=more.find(function(n){return n.id===dpg;});
  return '<div class="dl-seg">'+main.map(btn).join("")+'</div>'
    +'<div class="dl-more"><button class="ni dl-more-btn '+(cur?"on":"")+'" onclick="ctDlMore(event)">'+(cur?cur.l:"More")+' <span class="dl-caret">&#9662;</span></button>'
    +'<div class="dl-menu" id="dlMenu">'+more.map(btn).join("")+'</div></div>';
}
function ctDlClose(){var m=document.getElementById("dlMenu");if(m)m.classList.remove("open");}
function ctDlMore(e){
  if(e)e.stopPropagation();
  var m=document.getElementById("dlMenu");if(!m)return;
  m.classList.toggle("open");
  if(!window.__dlMenuBound){window.__dlMenuBound=1;document.addEventListener("click",function(ev){var mm=document.getElementById("dlMenu");if(mm&&!mm.contains(ev.target))mm.classList.remove("open");});}
}
// Overview as a board of columns (runs after the Overview HTML is in place; idempotent).
function ctDlBoard(){
  var el=document.getElementById("dC");
  if(!el||dpg!=="overview"||el.querySelector(".dl-board"))return;
  var kids=[].slice.call(el.children);
  if(kids.length<3)return; // still loading, or an empty-state page
  var t=function(n){return String(n.textContent||"").toLowerCase();};
  var pick=function(test){for(var i=0;i<kids.length;i++){if(test(kids[i])){return kids.splice(i,1)[0];}}return null;};
  var money=pick(function(n){return /your customer base/.test(t(n));});
  var won=pick(function(n){return /win-back results|came back/.test(t(n))&&!/who.s drifting/.test(t(n));});
  var drift=pick(function(n){return /who.s drifting|looking for your customers/.test(t(n));});
  var stats=pick(function(n){return n.classList&&n.classList.contains("sg");});
  var camp=pick(function(n){var h=n.querySelector&&n.querySelector(".dct");return !!h&&/^campaigns/i.test(String(h.textContent||"").trim());});
  var ship=pick(function(n){return /recent shipments/.test(t(n));});
  if(!money&&!drift&&!won)return;
  var glance=null;
  if(stats){
    glance=document.createElement("div");glance.className="dc";
    var rows=[].slice.call(stats.querySelectorAll(".sc")).map(function(sc){
      var l=sc.querySelector(".sl"),v=sc.querySelector(".sn");
      return '<div class="dl-row"><span>'+(l?l.innerHTML:"")+'</span><b>'+(v?v.innerHTML:"")+'</b></div>';
    }).join("");
    glance.innerHTML='<div>At a glance</div><div class="dl-list">'+rows+'</div>';
  }
  var col=function(title,tone,cards,plus){
    var c=document.createElement("div");c.className="dl-col "+tone;
    var live=cards.filter(Boolean);
    c.innerHTML='<div class="dl-colh"><span class="dl-colt">'+title+'</span>'+(plus?'<button title="New campaign" onclick="oCM()">+</button>':"")+'</div>';
    if(!live.length){var e=document.createElement("div");e.className="dl-empty";e.textContent="Nothing here yet.";c.appendChild(e);}
    live.forEach(function(k){c.appendChild(k);});
    return c;
  };
  var board=document.createElement("div");board.className="dl-board";
  board.appendChild(col("Your numbers","dl-blue",[money,glance]));
  board.appendChild(col("Who’s drifting","dl-red",[drift]));
  board.appendChild(col("Came back","dl-green",[won]));
  board.appendChild(col("Activity","dl-orange",[camp,ship],true));
  // Whatever is left (billing banner, two-step nudge, plan card, notices) stays on top, full width.
  var top=document.createElement("div");top.className="dl-top";
  kids.forEach(function(k){top.appendChild(k);});
  el.innerHTML="";
  if(top.children.length)el.appendChild(top);
  el.appendChild(board);
  // Droplist labels are calm sentence case, not all caps.
  [].slice.call(board.querySelectorAll(".dc>div:first-child:not(.dch)")).forEach(function(p){
    if(p.children.length>1)return;
    var s=String(p.textContent||"").replace(/\s+/g," ").trim();
    if(s&&s===s.toUpperCase()&&/[A-Z]/.test(s))p.textContent=s.charAt(0)+s.slice(1).toLowerCase();
  });
}
(function(){
  var _dlLoad=dLoad;
  dLoad=async function(){var r=await _dlLoad.apply(this,arguments);try{ctDlBoard();}catch(e){console.error("droplist board",e);}return r;};
})();
"""

NAV_START = '  <div class="sb-nav">${nav.map(n=>'
NAV_END = '.join("")}</div>\n  <div class="sb-foot">'
DGO = "function dGo(p){dpg=p;paintDash();dLoad();navSync();}\n"
HEAD = "</style>\n</head>\n<body>"


def main(path: str) -> None:
    p = pathlib.Path(path)
    s = p.read_text(encoding="utf-8")
    if MARK in s:
        print(f"{path}: already patched")
        return
    for a, n in ((NAV_START, 1), (NAV_END, 1), (DGO, 1), (HEAD, 1)):
        if s.count(a) != n:
            sys.exit(f"{path}: expected {n} of {a[:50]!r}, found {s.count(a)} - nothing written")
    i = s.index(NAV_START)
    j = s.index(NAV_END, i)
    s = s[:i] + '  <div class="sb-nav">${ctDlNav(nav)}</div>\n  <div class="sb-foot">' + s[j + len(NAV_END):]
    s = s.replace(DGO, DGO + JS)
    s = s.replace(HEAD, "</style>\n" + CSS + "</head>\n<body>")
    p.write_text(s, encoding="utf-8")
    print(f"{path}: patched")


if __name__ == "__main__":
    main(sys.argv[1])
