#!/usr/bin/env python3
"""Sign-up business type (2026-11-28, owner request): every category gets an "Other" tile;
picking it (or the Other category) shows a box to type their own type, and Continue waits
until they've typed it."""
import sys, pathlib
p = pathlib.Path(sys.argv[1]); s = p.read_text(encoding="utf-8")
if "function obOtherType" in s: print("already applied"); sys.exit(0)
def rep(a, b):
    global s
    assert s.count(a) == 1, "anchor: " + a[:70]
    s = s.replace(a, b)
INP = """"<input class='fi' id='obOtherInp' value='"+giftEsc(String(obOther||""))+"' placeholder='"+giftEsc(PH)+"' oninput='obOtherInput(this)' style='margin-bottom:0'/>\""""
rep("""        bizWrap="<div style='margin-top:16px;padding-top:16px;border-top:1px solid rgba(255,255,255,.07)'><p style='font-size:12px;color:rgba(240,244,255,.45);margin-bottom:12px'>Now pick your specific type:</p><div class='bg' style='grid-template-columns:repeat(3,1fr)'>"+bizGrid+"</div></div>";""",
"""        bizGrid+="<div class='bc "+(obB==="other"?"on":"")+"' onclick='obOtherType()'><div style='font-size:22px;margin-bottom:6px'>"+icoCat("other")+"</div><div style='font-size:12px;font-weight:700;margin-bottom:2px'>Other</div>"+(obB==="other"?"<div style='font-size:10px;color:#FFD166;font-weight:700'>✓ Type it below</div>":"")+"</div>";
        var PH=obCat==="beauty"?"e.g. Lash studio, Tanning salon...":obCat==="fitness"?"e.g. Pilates studio, Climbing gym...":obCat==="food"?"e.g. Juice bar, Food truck...":obCat==="retail"?"e.g. Florist, Bookstore...":obCat==="services"?"e.g. Dry cleaner, Car wash...":obCat==="tech"?"e.g. Web design studio, IT support...":"Type your type of business";
        bizWrap="<div style='margin-top:16px;padding-top:16px;border-top:1px solid rgba(255,255,255,.07)'><p style='font-size:12px;color:rgba(240,244,255,.45);margin-bottom:12px'>Now pick your specific type:</p><div class='bg' style='grid-template-columns:repeat(3,1fr)'>"+bizGrid+"</div>"+(obB==="other"?"<p style='font-size:12px;color:rgba(240,244,255,.45);margin:14px 0 8px'>Don't see yours? Type your type of business:</p>"+"<input class='fi' id='obOtherInp' value='"+giftEsc(String(obOther||""))+"' placeholder='"+giftEsc(PH)+"' oninput='obOtherInput(this)' style='margin-bottom:0'/>":"")+"</div>";""")
rep("""placeholder='e.g. Tattoo Studio, Florist, Law Firm...' oninput='obOther=this.value;obB=this.value.length>1?String.fromCharCode(111,116,104,101,114):null' style='margin-bottom:0'/>""",
    """placeholder='e.g. Tattoo Studio, Florist, Law Firm...' oninput='obOtherInput(this)' style='margin-bottom:0'/>""")
rep("""    var canCont=obB||(obCat==="other"&&obOther.length>1);""",
    """    var canCont=!!obB&&(obB!=="other"||String(obOther||"").trim().length>1);""")
rep("""<button class='btn-full btn-gold' style='margin-top:16px;"+(canCont?"":"opacity:.4;cursor:not-allowed")+"' "+(canCont?"":"disabled")+" onclick='oNxt()'>Continue →</button>";""",
    """<button id='obCont' class='btn-full btn-gold' style='margin-top:16px;"+(canCont?"":"opacity:.4;cursor:not-allowed")+"' "+(canCont?"":"disabled")+" onclick='oNxt()'>Continue →</button>";""")
rep("function oBiz(id){", """function obOtherType(){obB="other";aiHint='';R();setTimeout(function(){var i=document.getElementById("obOtherInp");if(i){i.focus();i.scrollIntoView({block:"center",behavior:"smooth"});}},40);}
function obOtherInput(el){obOther=el.value;obB="other";var ok=String(obOther).trim().length>1,b=document.getElementById("obCont");if(b){b.disabled=!ok;b.style.opacity=ok?"1":".4";b.style.cursor=ok?"pointer":"not-allowed";}try{saveOnboardingProgress();}catch(e){}}
function oBiz(id){""")
# quiz tailoring: an "Other" type still uses its category's wording
if "function spqCat()" in s:
    rep("""if(CATS[i].biz.some(function(b){return b.id===id;}))return CATS[i].id;}}catch(e){}return "other";}""",
        """if(CATS[i].biz.some(function(b){return b.id===id;}))return CATS[i].id;}if(typeof obCat!=="undefined"&&obCat)return obCat;}catch(e){}return "other";}""")
    rep("""function spqBizLabel(){try{var b=getBizById(spqBizId());""", """function spqBizLabel(){try{if(spqBizId()==="other"&&typeof obOther!=="undefined"&&String(obOther).trim())return String(obOther).trim().slice(0,40);var b=getBizById(spqBizId());""")
p.write_text(s, encoding="utf-8"); print("applied")
