#!/usr/bin/env python3
"""Double-click to flip the postcard and the self-mailer (PREVIEW, 2026-11-29). Needs mail_choice_patch.
Owner: "when you double click post card and self mailer it should flip".

- Postcard: one card at a time (front), double-click turns it over to the back with a 3D flip, and again
  to the front. A small "Flip" button does the same on phones (double-tap isn't reliable there).
- Self-mailer: double-click the mailer turns it from Outside to Inside (and back) with a flip; the
  Outside / Inside buttons still work.
Idempotent (MARK). Usage: python3 site-patches/mail_flip_patch.py <index.html>
"""
import sys

MARK = "/*ct-mail-flip*/"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)
if "/*ct-mail-choice*/" not in s:
    sys.exit("missing prerequisite: mail_choice_patch")


def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"anchor found {n} times: {old[:90]}")
    s = s.replace(old, new)


# 1) Postcard: a flip card instead of front + back side by side.
rep("""return '<div style="max-width:560px">'+pcPreviewCard(des,color,logo,biz,msg).split("color:rgba(240,244,255,.4)").join("color:#3A3F47")+'</div>';""",
    """return ctMcFlipCard(pcFront(des,color,logo,biz),ctMcBack(des,color,logo,biz,msg));""")

# 2) Self-mailer: double-click the stage.
rep("""'<div class="ctam-stage" id="ctamStage"><div class="ctam-scaler" id="ctamScaler">'+ctamRenderCat(CTAM.side)+'</div></div>')""",
    """'<div class="ctam-stage" id="ctamStage" ondblclick="ctMcFlipMailer()" title="Double-click to flip" style="cursor:pointer;user-select:none;-webkit-user-select:none"><div class="ctam-scaler" id="ctamScaler">'+ctamRenderCat(CTAM.side)+'</div></div>')""")

# 3) The code.
rep("function ctMcPostcardView(){", MARK + r'''
var CTMC={back:false};
// The back of the 4x6, cut from the campaign modal's front+back preview so both stay one design.
function ctMcBack(des,color,logo,biz,msg){
 var t=document.createElement("div");t.innerHTML=pcPreviewCard(des,color,logo,biz,msg);
 var row=t.firstElementChild,pane=row&&row.children[1],box=pane&&pane.firstElementChild;
 return box?box.innerHTML:"";
}
function ctMcFlipCard(front,back){
 var face='position:absolute;inset:0;backface-visibility:hidden;-webkit-backface-visibility:hidden;border-radius:10px;overflow:hidden;border:1px solid rgba(0,0,0,.15);box-shadow:0 4px 16px rgba(0,0,0,.18)';
 return '<div style="max-width:440px">'
  +'<div ondblclick="ctMcFlipPc()" title="Double-click to flip" style="cursor:pointer;perspective:1400px;user-select:none;-webkit-user-select:none">'
  +'<div id="ctMcIn" style="position:relative;width:100%;aspect-ratio:3/2;transition:transform .6s cubic-bezier(.3,.7,.3,1);transform-style:preserve-3d;transform:rotateY('+(CTMC.back?180:0)+'deg)">'
  +'<div style="'+face+'">'+front+'</div>'
  +'<div style="'+face+';transform:rotateY(180deg)">'+back+'</div></div></div>'
  +'<div style="display:flex;align-items:center;gap:10px;margin-top:10px;font-size:12.5px;color:#3A3F47">'
  +'<button type="button" class="btn btn-ghost" style="padding:5px 12px;font-size:12.5px" onclick="ctMcFlipPc()">Flip</button>'
  +'<span id="ctMcSide">'+(CTMC.back?"Back":"Front")+' · double-click to flip</span></div></div>';
}
function ctMcFlipPc(){
 CTMC.back=!CTMC.back;
 var i=document.getElementById("ctMcIn");if(i)i.style.transform="rotateY("+(CTMC.back?180:0)+"deg)";
 var l=document.getElementById("ctMcSide");if(l)l.textContent=(CTMC.back?"Back":"Front")+" · double-click to flip";
}
function ctMcFlipMailer(){
 var go=function(){
  CTAM.side=CTAM.side==="inside"?"outside":"inside";ctamDraw();
  var n=document.getElementById("ctamStage");if(!n)return;
  n.style.transition="none";n.style.transform="perspective(1600px) rotateY(-90deg)";
  requestAnimationFrame(function(){requestAnimationFrame(function(){n.style.transition="transform .28s ease-out";n.style.transform="perspective(1600px) rotateY(0deg)";});});
 };
 var st=document.getElementById("ctamStage");
 if(!st||(window.matchMedia&&window.matchMedia("(prefers-reduced-motion: reduce)").matches)){go();return;}
 st.style.transition="transform .28s ease-in";st.style.transform="perspective(1600px) rotateY(90deg)";
 setTimeout(go,280);
}
function ctMcPostcardView(){''')

open(path, "w", encoding="utf-8").write(s)
print("patched")
