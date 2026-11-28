#!/usr/bin/env python3
"""Automatic "welcome-back mailer" from the business's website (PREVIEW ONLY until Shopify approves).

1. Signup asks for an optional Business Website and saves it to clicktide.website.
2. The Overview shows a card with the business's sample mailer, built automatically:
   the site-brand-scan edge function reads the website (logo, colors, hours, photos; stock photos and
   close-up faces skipped); photos too small for print are sharpened automatically by photo-enhance
   (Cloudinary, once CLOUDINARY_URL is set). No editor: one tap to confirm the photos are theirs.
   No website yet: one box to add it.

Idempotent (MARK). Usage: python3 site-patches/auto_mailer_patch.py <index.html>
Helpers go before `function shippingAddressComplete(a){` (never next to mfaStepUp: the security
script's idx-mfa-block must stay contiguous).
"""
import sys

MARK = "/* ct-auto-mailer */"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)

def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"anchor found {n} times: {old[:80]}")
    s = s.replace(old, new)

# 1) signup: website field after Business Email
rep('<input class="fi" id="oBem" value="${giftEsc(obBem)}" type="email" placeholder="hello@business.com" oninput="obBem=this.value"/></div>',
    '<input class="fi" id="oBem" value="${giftEsc(obBem)}" type="email" placeholder="hello@business.com" oninput="obBem=this.value"/></div>'
    '<div class="fg"><label class="fl">Business Website <span style="opacity:.5;text-transform:none">(optional, we\'ll use it to design your mail)</span></label>'
    '<input class="fi" id="oWeb" value="${giftEsc(obWeb)}" placeholder="yourbusiness.com" autocomplete="url" oninput="obWeb=this.value"/></div>')
# 2) save it: new account + edit path + profile row
rep('const meta={business_name:n,contact_name:nm,phone:ph,business_phone:bph,business_email:bem,address:addr,city:city,state:state,zip:zip,plan:chosenPlan,',
    'const meta={website:ctWebNorm(obWeb),business_name:n,contact_name:nm,phone:ph,business_phone:bph,business_email:bem,address:addr,city:city,state:state,zip:zip,plan:chosenPlan,')
rep('const ok=await setBizFields({business_name:n,contact_name:nm,phone:ph,business_phone:bph,business_email:bem,address:addr2?addr+", "+addr2:addr,city:city,state:state,zip:zip,business_type:obB||obCat||"other",selected_plan:chosenPlan});',
    'const ok=await setBizFields({website:ctWebNorm(obWeb),business_name:n,contact_name:nm,phone:ph,business_phone:bph,business_email:bem,address:addr2?addr+", "+addr2:addr,city:city,state:state,zip:zip,business_type:obB||obCat||"other",selected_plan:chosenPlan});')
rep('zip:(extra&&extra.zip)||m.zip||"",', 'zip:(extra&&extra.zip)||m.zip||"",\n      website:(extra&&extra.website)||m.website||"",')
# 3) Overview card
rep('el.innerHTML=paidBanner+ctMfaNudgeSlot(bal)+', 'el.innerHTML=paidBanner+ctMfaNudgeSlot(bal)+ctAutoMailerSlot()+')

HELPERS = r'''
''' + MARK + r'''
var obWeb="";
function ctWebNorm(v){v=String(v||"").trim();if(!v)return "";if(!/^https?:\/\//i.test(v))v="https://"+v;try{var u=new URL(v);return u.protocol==="https:"||u.protocol==="http:"?u.origin+(u.pathname==="/"?"":u.pathname):"";}catch(e){return "";}}
var CTAM={site:"",scan:null,side:"outside",coverIdx:0,busy:false,err:""};
var CTAM_T={
 gym:{you:"Your <span>routine,</span><br>remembered.",sub:"From your check-ins this year",stats:[["38","Check-ins this year","More than most members!"],["6 am","Your usual time","An early-morning regular"],["Mon","Your favorite day","Mon, Wed and Fri"]],head:"Alex, we saved<br>your <span>spot.</span>",lede:"It's been a few weeks. Your routine is right where you left it, and there's something inside to get you back in.",newT:"What's waiting for you",backH:"Same floor.<br>Same racks.<br>Your spot's still here.",last:"Last check-in: Sept 30. We noticed!",offers:[["Free week","come back on us"],["Bring a friend","free day pass for them"],["$25 off","when you rejoin"]]},
 cafe:{you:"Your <span>usual,</span><br>remembered.",sub:"From your visits this year",stats:[["14×","Your usual order","Always the same, always good"],["9×","Your favorite extra","Your go-to on the side"],["Sat","Your favorite day","Usually around 9 a.m."]],head:"Alex, we saved<br>your <span>favorites.</span>",lede:"Your usual is ready when you are, and there's a little something inside to welcome you back.",newT:"Try something new",backH:"Same corner.<br>Same oven.<br>Same seat by the window.",last:"Last time you came in: Oct 12. We noticed!",offers:[["Free treat","with any drink"],["$5 off","an order of $20+"],["$10 off","an order of $40+"]]},
 restaurant:{you:"Your <span>favorites,</span><br>remembered.",sub:"From your visits this year",stats:[["6×","Your go-to dish","Ordered almost every visit"],["Fri","Your usual night","Table for two"],["$42","Your usual check","Plus dessert, sometimes!"]],head:"Alex, your table<br>is <span>waiting.</span>",lede:"We haven't seen you in a while. Your favorites are still on the menu, and there's something inside for your next visit.",newT:"New on the menu",backH:"Same kitchen.<br>Same recipes.<br>Same warm welcome.",last:"Last visit: Oct 4. We noticed!",offers:[["Free dessert","with any entrée"],["$10 off","a check of $50+"],["$20 off","a check of $100+"]]},
 salon:{you:"Your <span>look,</span><br>remembered.",sub:"From your appointments this year",stats:[["6 wks","Your usual rhythm","Time for a refresh"],["Cut","Your usual service","Cut and style"],["Thu","Your usual day","Late afternoon"]],head:"Alex, your chair<br>is <span>ready.</span>",lede:"It's been a little longer than usual. Book your next visit and there's something inside to welcome you back.",newT:"New this season",backH:"Same chair.<br>Same team.<br>Your look, looked after.",last:"Last visit: Sept 22. We noticed!",offers:[["Free treatment","with any cut"],["$10 off","any service $50+"],["$25 off","any service $120+"]]},
 retail:{you:"Your <span>favorites,</span><br>remembered.",sub:"From your visits this year",stats:[["5×","Your favorite aisle","You know what you like"],["Sat","Your usual day","Late morning"],["$38","Your usual basket","Thanks for shopping local!"]],head:"Alex, we saved<br>you <span>something.</span>",lede:"New things have landed since your last visit, and there's a little something inside for you.",newT:"Just in",backH:"Same shop.<br>Same faces.<br>New things to find.",last:"Last visit: Oct 2. We noticed!",offers:[["Free gift","with any purchase"],["$10 off","a purchase of $50+"],["$25 off","a purchase of $100+"]]},
 nails:{you:"Your <span>nails,</span><br>remembered.",sub:"From your appointments this year",stats:[["3 wks","Your usual rhythm","Time for a fresh set"],["Gel","Your usual service","Gel manicure"],["Sat","Your usual day","Late morning"]],head:"Alex, your nails<br>are <span>due.</span>",lede:"It's been a little longer than usual. Book your next set and there's something inside to welcome you back.",newT:"New this season",backH:"Same chair.<br>Same artists.<br>Your nails, looked after.",last:"Last visit: Sept 22. We noticed!",offers:[["Free nail art","on any set"],["$10 off","any service $50+"],["$20 off","any service $90+"]]},
 auto:{you:"Your <span>car,</span><br>remembered.",sub:"From your service visits",stats:[["5k mi","Since your last service","Probably time for a check"],["Oil","Your usual service","Synthetic blend"],["6 mo","Your usual rhythm","Right on schedule"]],head:"Alex, your car<br>is <span>due.</span>",lede:"It's been about six months since we saw you. Book your next service and there's something inside for you.",newT:"What we can do",backH:"Same bays.<br>Same crew.<br>Same honest work.",last:"Last service: May 30. We noticed!",offers:[["Free inspection","with any service"],["$15 off","a service of $75+"],["$40 off","a service of $250+"]]}
};
function ctamType(){var nm=String(((typeof bizLock!=="undefined"&&bizLock&&bizLock.business_name)||"")+" "+(CTAM.site||"")+" "+((CTAM.scan&&CTAM.scan.business_name)||"")).toLowerCase();if(/\bnails?\b|nailbar|nail bar|manicure/.test(nm))return "nails";var map={gym:"gym",fitness:"gym",cafe:"cafe",coffee:"cafe",bakery:"cafe",restaurant:"restaurant",bar:"restaurant",salon:"salon",barber:"salon",spa:"salon",beauty:"salon",nails:"salon",retail:"retail",auto:"auto",carwash:"auto"};
 var own=String((typeof bizLock!=="undefined"&&bizLock&&bizLock.business_type)||"").toLowerCase();
 for(var k in map){if(own.indexOf(k)>=0)return map[k];}
 var s=CTAM.scan&&CTAM.scan.business_type;return map[s]||"retail";}
function ctamEsc(v){return String(v==null?"":v).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});}
function ctamUrl(u){return "url('"+String(u).replace(/[\n\r\\]/g,"").replace(/'/g,"%27").replace(/"/g,"%22").replace(/\(/g,"%28").replace(/\)/g,"%29")+"')";}
function ctamHex(h){var m=/^#?([0-9a-f]{6})$/i.exec(h||"");if(!m)return null;var n=parseInt(m[1],16);return [n>>16&255,n>>8&255,n&255];}
function ctamMix(h,t,k){var a=ctamHex(h),b=ctamHex(t);if(!a||!b)return h;return "#"+a.map(function(v,i){return Math.round(v+(b[i]-v)*k).toString(16).padStart(2,"0");}).join("");}
function ctamLum(h){var c=ctamHex(h)||[0,0,0];function f(v){v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4);}return .2126*f(c[0])+.7152*f(c[1])+.0722*f(c[2]);}
function ctamUsable(p){return p&&!p.stock&&!p.faces_closeup&&!p.has_overlay&&["logo","graphic_or_text"].indexOf(p.kind)<0;}
function ctamPhotos(){var sc=CTAM.scan;if(!sc)return [];return (sc.photos||[]).map(function(p,i){return Object.assign({i:i},p);}).filter(ctamUsable).sort(function(a,b){return ((b.cover_score||0)-(b.maybe_stock?4:0)-(b.has_overlay?6:0)-(b.unchecked?8:0))-((a.cover_score||0)-(a.maybe_stock?4:0)-(a.has_overlay?6:0)-(a.unchecked?8:0));});}
function ctamPick(){var ps=ctamPhotos();if(!ps.length)return {cover:null,teaser:null,inside:null};var c=ps[CTAM.coverIdx%ps.length];var rest=ps.filter(function(p){return p!==c;});return {cover:c,teaser:rest[0]||c,inside:rest[1]||rest[0]||c};}
function ctamNeed(slot){return {cover:[1800,1410],teaser:[1500,570],inside:[1500,900]}[slot];}
function ctamSharp(p,slot){if(!p||!p.w)return 1;var n=ctamNeed(slot);return Math.min(p.w/n[0],p.h/n[1])*(p.enhanced?2:1);}
function ctamPhotoCss(p){if(!p)return "";return "background-image:"+ctamUrl(p.enhanced||p.url)+";background-size:cover;background-position:center";}
function ctamRender(side){
 var sc=CTAM.scan||{},T=CTAM_T[ctamType()];
 var own=(localStorage.getItem("ct_brand_color")||"");
 var p=(own&&own.toUpperCase()!=="#FFD166")?own:((sc.colors||[])[0]||"#1f2937");
 var d=ctamLum(p)>.35?ctamMix(p,"#000000",.55):ctamMix(p,"#000000",.35);
 var a=(sc.colors||[]).filter(function(c){return c!==p&&Math.abs(ctamLum(c)-ctamLum(d))>.3;})[0]||"#FFD23F";
 var l=ctamMix(p,"#ffffff",.9),pt=ctamLum(p)>.45?"#111":"#fff";
 var font=((sc.fonts||[])[0]||"Inter").replace(/[^\w \-]/g,"");
 var name=ctamEsc((bizLock&&bizLock.business_name)||sc.business_name||"Your business");
 var logoU=(typeof brandLogoUrl!=="undefined"&&brandLogoUrl)||(bizLock&&bizLock.logo_url)||(sc.logo&&(sc.logo.enhanced||sc.logo.url))||"";
 var logo=logoU?'<img class="logo" src="'+ctamEsc(logoU)+'" alt="">':'<div class="wm hf">'+name+'</div>';
 var pick=ctamPick(),hours=(sc.hours||[]).slice(0,7),facts=(sc.facts||[]).slice(0,4);
 var addr=ctamEsc((bizLock&&bizLock.address)?[bizLock.address,bizLock.city,bizLock.state].filter(Boolean).join(", "):(sc.address||""));
 var phone=ctamEsc((bizLock&&bizLock.business_phone)||sc.phone||"");
 var host=ctamEsc(String(CTAM.site||"").replace(/^https?:\/\/(www\.)?/,""));
 var vars="--p:"+p+";--d:"+d+";--a:"+a+";--l:"+l+";--pt:"+pt+";--hf:'"+font+"';";
 if(side==="outside")return '<div class="m" style="'+vars+'">'
  +'<div class="pn back">'+logo+'<h2 class="hf">'+T.backH+'</h2><p>'+ctamEsc(sc.tagline||"Come as you are. We'd love to see you again.")+'</p>'
  +(hours.length?'<div class="hours">'+hours.map(function(h){return '<div><span>'+ctamEsc(h.days)+'</span><b>'+ctamEsc(h.time)+'</b></div>';}).join("")+'</div>':"")
  +'<div class="chips">'+(addr?'<span>'+addr+'</span>':"")+(phone?'<span>'+phone+'</span>':"")+(host?'<span>'+host+'</span>':"")+'</div>'
  +'<p class="hand" style="font-size:32px;color:var(--p);margin-top:24px;transform:rotate(-2deg)">— see you soon, the '+name+' team</p><div class="smp">Sample · made automatically by Clicktide</div></div>'
  +'<div class="pn addr">'+logo+'<div class="stamp">PRESORTED<br>FIRST-CLASS<br>US POSTAGE PAID</div>'
  +'<div class="teaser">'+(pick.teaser?'<div class="photo" style="'+ctamPhotoCss(pick.teaser)+'"></div>':"")+'<div class="bd"><div class="eb" style="color:var(--p)">Inside: just for you</div><h3 class="hf">Your favorites, what\'s new and 3 welcome back offers</h3></div></div>'
  +'<p class="optout">Rather not get mail from us? Just let us know in person.</p><div class="label">Alex Sample<br>100 Example Ave<br>Hometown, NY 10000</div><div class="smp" style="left:auto;right:18px">Sample address</div></div>'
  +'<div class="pn cover">'+(pick.cover?'<div class="photo" style="height:470px;'+ctamPhotoCss(pick.cover)+'"></div><div class="fade"></div>':'<div style="height:470px;background:linear-gradient(135deg,var(--p),var(--d))"></div>')
  +'<div class="lg">'+logo+'</div><div class="txt"><h1 class="hf">'+T.head+'</h1><p>'+T.lede+'</p><span class="cta">3 offers inside</span></div><div class="smp" style="color:#fff">Sample'+(pick.cover&&host?' · photo from '+host:"")+'</div></div></div>';
 return '<div class="m" style="'+vars+'">'
  +'<div class="pn yours"><div class="eb" style="color:var(--p)">Your '+name+'</div><h2 class="hf">'+T.you+'</h2><p style="font-size:16px;color:#6b7280;margin:0">'+T.sub+'</p>'
  +T.stats.map(function(s){return '<div class="stat"><div class="n">'+s[0]+'</div><div><div class="t">'+s[1]+'</div><div class="s">'+s[2]+'</div></div></div>';}).join("")
  +'<p class="hand" style="font-size:30px;color:var(--d);margin-top:20px;transform:rotate(-2deg)">'+T.last+'</p><div class="smp">Sample customer data</div></div>'
  +'<div class="pn new"><div class="eb" style="color:var(--p)">'+T.newT+'</div>'+(pick.inside?'<div class="photo" style="height:300px;border-radius:22px;margin-top:18px;'+ctamPhotoCss(pick.inside)+'"></div>':"")
  +'<h2 class="hf">'+name+'</h2>'+(facts.length?facts:["Friendly faces","Easy to get to","Something new every season"]).map(function(f){return '<div class="li"><i>✓</i><span>'+ctamEsc(f)+'</span></div>';}).join("")+'</div>'
  +'<div class="pn coup"><div class="eb" style="text-align:center;color:var(--a)">Welcome back offers · just for you</div>'
  +T.offers.map(function(o){return '<div class="cp"><div class="big hf">'+o[0]+'</div><div class="what">'+o[1]+'</div></div>';}).join("")
  +'<div class="qr"><div class="qrb"></div><div class="tx"><b>Scan at the counter</b> or show this card.<br>Your code: <b>CT-8R2T</b><br>One use per offer.</div></div><div class="exp">Good through Jan 4, 2027</div><div class="smp" style="color:var(--pt)">Sample offers</div></div></div>';
}
function ctAutoMailerSlot(){setTimeout(ctAutoMailerLoad,0);return '<div id="ctAM"></div>';}
function ctamCard(inner){return '<div class="ctam card" style="background:#fff;border:1px solid #E6E8EC;border-radius:16px;padding:18px;margin-bottom:16px">'+inner+'</div>';}
function ctamDraw(){
 var el=document.getElementById("ctAM");if(!el)return;
 var head='<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:10px"><div style="font-weight:800;font-size:16px;color:#0F1115">Your welcome-back mailer</div><span style="font-size:11px;font-weight:700;background:#F1F2F4;color:#0F1115;padding:3px 9px;border-radius:99px">Made automatically</span>';
 if(!CTAM.site){
  el.innerHTML=ctamCard(head+'</div><p style="font-size:13.5px;color:#0F1115;margin:0 0 10px">Add your website and we\'ll design a mailer for your regulars automatically, with your logo, colors, hours and photos.</p><div style="display:flex;gap:8px;flex-wrap:wrap"><input class="fi" id="ctamWeb" placeholder="yourbusiness.com" style="flex:1;min-width:200px;margin:0"/><button class="btn btn-gold" onclick="ctamSaveSite()">Design my mailer</button></div>'+(CTAM.err?'<div style="color:#B42318;font-size:13px;margin-top:8px">'+ctamEsc(CTAM.err)+'</div>':""));
  return;}
 if(CTAM.busy&&!CTAM.scan){el.innerHTML=ctamCard(head+'</div><p style="font-size:13.5px;color:#0F1115;margin:0">Designing your mailer from '+ctamEsc(CTAM.site.replace(/^https?:\/\/(www\.)?/,""))+'… this takes about 20 seconds.</p>');return;}
 if(!CTAM.scan){el.innerHTML=ctamCard(head+'</div><p style="font-size:13.5px;color:#B42318;margin:0 0 8px">'+ctamEsc(CTAM.err||"We couldn't read your website.")+'</p><button class="btn btn-ghost" onclick="ctamRetry()">Try again</button>');return;}
 var ok=localStorage.getItem("ct_am_ok_"+CTAM.site);
 var ps=ctamPhotos();
 var sideBtn=function(k,t){return '<button class="btn '+(CTAM.side===k?'btn-gold':'btn-ghost')+'" style="padding:6px 12px;font-size:12.5px" onclick="CTAM.side=\''+k+'\';ctamDraw()">'+t+'</button>';};
 el.innerHTML=ctamCard(head+(ok?'<span style="font-size:11px;font-weight:700;background:#DCFCE7;color:#15803D;padding:3px 9px;border-radius:99px">Ready</span>':"")+'<span style="margin-left:auto;display:flex;gap:6px">'+sideBtn("outside","Outside")+sideBtn("inside","Inside")+'</span></div>'
  +'<div class="ctam-stage" id="ctamStage"><div class="ctam-scaler" id="ctamScaler">'+ctamRender(CTAM.side)+'</div></div>'
  +'<div style="font-size:12.5px;color:#0F1115;margin-top:8px">Made from '+ctamEsc(CTAM.site.replace(/^https?:\/\/(www\.)?/,""))+'. The customer, visits and QR code are samples; real mail uses your real regulars and your offers.'+(ps.length>1?' <a href="#" onclick="CTAM.coverIdx++;ctamDraw();return false" style="color:#0F1115;font-weight:700">Use a different cover photo</a>':"")+'</div>'
  +(ok?'<div style="margin-top:10px;font-size:13px;color:#15803D;font-weight:700">✓ Your mailer is ready. We\'ll use this design when you mail your drifting regulars.</div>'
      :(ps.length?'<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:12px"><button class="btn btn-gold" onclick="ctamApprove()">Looks good, use my photos</button><span style="font-size:12px;color:#0F1115">By tapping, you confirm you own these photos and logo or have the right to use them in printed mail.</span></div>'
                  :'<div style="margin-top:10px;font-size:13px;color:#0F1115">We didn\'t find photos we could use on your website (we skip stock photos and close-up faces), so your mailer uses your brand colors.</div>')));
 ctamFit();
}
function ctamFit(){var st=document.getElementById("ctamStage"),sc=document.getElementById("ctamScaler");if(!st||!sc)return;var k=st.clientWidth/1800;sc.style.transform="scale("+k+")";st.style.height=(900*k)+"px";}
window.addEventListener("resize",ctamFit);
async function ctamSaveSite(){
 var v=ctWebNorm((document.getElementById("ctamWeb")||{}).value);
 if(!v){CTAM.err="Enter your website address, like yourbusiness.com.";ctamDraw();return;}
 CTAM.err="";
 if(!DEMO&&typeof setBizFields==="function"){try{await setBizFields({website:v});}catch(e){}}
 if(bizLock)bizLock.website=v;
 CTAM.site=v;CTAM.scan=null;ctAutoMailerLoad();
}
function ctamRetry(){CTAM.scan=null;CTAM.err="";try{localStorage.removeItem("ct_am_scan_"+CTAM.site);}catch(e){}ctAutoMailerLoad();}
function ctamApprove(){try{localStorage.setItem("ct_am_ok_"+CTAM.site,new Date().toISOString());}catch(e){}ctamDraw();}
async function ctAutoMailerLoad(){
 var site=ctWebNorm((typeof bizLock!=="undefined"&&bizLock&&bizLock.website)||CTAM.site||"");
 CTAM.site=site;
 if(!site){ctamDraw();return;}
 if(!CTAM.scan){try{var c=JSON.parse(localStorage.getItem("ct_am_scan_"+site)||"null");if(c&&Date.now()-c.t<6*864e5)CTAM.scan=c.d;}catch(e){}}
 if(!CTAM.scan&&!CTAM.busy){
  CTAM.busy=true;ctamDraw();
  try{
   var tok=(typeof S!=="undefined"&&S&&S.token)||"";
   var r=await fetch(FN+"/site-brand-scan",{method:"POST",headers:Object.assign({"Content-Type":"application/json"},tok&&!DEMO?{Authorization:"Bearer "+tok}:{}),body:JSON.stringify({url:site})});
   var d=await r.json().catch(function(){return {};});
   if(d&&d.ok){CTAM.scan=d;try{localStorage.setItem("ct_am_scan_"+site,JSON.stringify({t:Date.now(),d:d}));}catch(e){}}
   else CTAM.err=(d&&d.error)||"We couldn't read your website.";
  }catch(e){CTAM.err="We couldn't read your website.";}
  CTAM.busy=false;
 }
 ctamDraw();
 ctamAutoSharpen();
}
// Photos too small for print are sharpened automatically (once each) when photo sharpening is switched on.
async function ctamAutoSharpen(){
 if(!CTAM.scan||CTAM.sharpening)return;CTAM.sharpening=true;
 try{
  var pick=ctamPick(),changed=false;
  var slots=[["cover",pick.cover],["teaser",pick.teaser],["inside",pick.inside]];
  for(var i=0;i<slots.length;i++){
   var p=slots[i][1];if(!p||p.enhanced||p.enhanceTried||ctamSharp(p,slots[i][0])>=1)continue;
   var orig=CTAM.scan.photos[p.i];orig.enhanceTried=true;
   var tok=(typeof S!=="undefined"&&S&&S.token)||"";
   var r=await fetch(FN+"/photo-enhance",{method:"POST",headers:Object.assign({"Content-Type":"application/json"},tok&&!DEMO?{Authorization:"Bearer "+tok}:{}),body:JSON.stringify({url_key:CTAM.scan.url_key,photo:p.i})});
   if(r.status===501)break; // not switched on yet
   var d=await r.json().catch(function(){return {};});
   if(d&&d.ok&&d.enhanced_url){orig.enhanced=d.enhanced_url;changed=true;}
  }
  if(changed){try{localStorage.setItem("ct_am_scan_"+CTAM.site,JSON.stringify({t:Date.now(),d:CTAM.scan}));}catch(e){}ctamDraw();}
 }catch(e){}
 CTAM.sharpening=false;
}
'''
rep('function shippingAddressComplete(a){', HELPERS + '\nfunction shippingAddressComplete(a){')

CSS = r'''<style id="ct-auto-mailer">
.ctam-stage{width:100%;overflow:hidden;border-radius:12px;background:#E6E8EC;position:relative}
.ctam-scaler{transform-origin:0 0;width:1800px;height:900px}
.ctam .m{--p:#204292;--d:#14295E;--a:#FFD23F;--l:#E9EEF9;--pt:#fff;--hf:Inter;font-family:Inter,Arial,sans-serif;color:#111;width:1800px;height:900px;display:grid;grid-template-columns:600px 600px 600px;background:#fff;text-align:left}
.ctam .m .pn{position:relative;height:900px;padding:52px 50px;overflow:hidden}
.ctam .m .pn+.pn{border-left:2px dashed rgba(0,0,0,.12)}
.ctam .m .hf{font-family:var(--hf),Inter,Arial,sans-serif}
.ctam .m .eb{font-size:14px;letter-spacing:.2em;text-transform:uppercase;font-weight:800}
.ctam .m .hand{font-family:Caveat,'Comic Sans MS',cursive}
.ctam .m .smp{position:absolute;bottom:14px;left:50px;font-size:11px;letter-spacing:.16em;text-transform:uppercase;opacity:.6}
.ctam .m .logo{height:62px;max-width:240px;object-fit:contain;object-position:left center;display:block}
.ctam .m .wm{font-weight:900;font-size:28px;line-height:1.05;max-width:300px;color:var(--d)}
.ctam .m .photo{background-color:#cbd5e1}
.ctam .m .cover{background:var(--d);color:#fff;padding:0}
.ctam .m .cover .fade{position:absolute;left:0;right:0;top:300px;height:172px;background:linear-gradient(transparent,var(--d))}
.ctam .m .cover .lg{position:absolute;top:40px;left:46px;background:rgba(255,255,255,.94);padding:10px 14px;border-radius:12px;box-shadow:0 6px 20px rgba(0,0,0,.25)}
.ctam .m .cover .lg .logo{height:50px}
.ctam .m .cover .txt{position:absolute;left:50px;right:46px;top:378px}
.ctam .m .cover h1{font-weight:900;font-size:56px;line-height:1.02;margin:0;color:#fff}
.ctam .m .cover h1 span{color:var(--a)}
.ctam .m .cover p{font-size:19px;line-height:1.45;margin:16px 0 0;opacity:.92;color:#fff}
.ctam .m .cta{display:inline-block;margin-top:22px;background:var(--a);color:var(--d);font-weight:900;font-size:16px;letter-spacing:.08em;text-transform:uppercase;padding:14px 24px;border-radius:999px}
.ctam .m .addr{background:var(--l)}
.ctam .m .stamp{position:absolute;top:52px;right:50px;width:130px;height:84px;border:2px solid #111;display:grid;place-items:center;text-align:center;font-size:11px;font-weight:800;line-height:1.35}
.ctam .m .teaser{background:#fff;border-radius:20px;margin-top:44px;overflow:hidden;border:1px solid rgba(0,0,0,.08)}
.ctam .m .teaser .photo{height:190px}
.ctam .m .teaser .bd{padding:22px 26px}
.ctam .m .teaser h3{font-weight:800;font-size:26px;line-height:1.15;margin:8px 0 0}
.ctam .m .label{position:absolute;left:50px;right:50px;bottom:56px;background:#fff;border:1px solid rgba(0,0,0,.1);border-radius:8px;padding:24px 28px;font-family:"Courier New",monospace;font-size:19px;line-height:1.45}
.ctam .m .optout{position:absolute;left:50px;right:50px;bottom:228px;font-size:12px;color:#555;margin:0}
.ctam .m .back h2{font-weight:900;font-size:38px;line-height:1.08;margin:30px 0 14px;color:var(--d)}
.ctam .m .back p{font-size:17px;line-height:1.5;color:#4b5563;margin:0}
.ctam .m .hours{margin-top:22px;border-top:2px solid var(--d)}
.ctam .m .hours div{display:flex;justify-content:space-between;gap:16px;padding:7px 0;border-bottom:1px solid rgba(0,0,0,.08);font-size:16px}
.ctam .m .chips{display:flex;gap:8px;flex-wrap:wrap;margin-top:18px}
.ctam .m .chips span{background:var(--l);color:var(--d);font-weight:700;font-size:13px;padding:8px 13px;border-radius:999px}
.ctam .m .yours{background:var(--l)}
.ctam .m .yours h2{font-weight:900;font-size:48px;line-height:1.02;margin:14px 0 6px;color:var(--d)}
.ctam .m .yours h2 span{color:var(--p)}
.ctam .m .stat{background:#fff;border-radius:18px;padding:18px 22px;margin-top:14px;display:flex;align-items:center;gap:18px;border:1px solid rgba(0,0,0,.06)}
.ctam .m .stat .n{font-weight:900;font-size:36px;color:var(--p);min-width:104px;line-height:1}
.ctam .m .stat .t{font-weight:700;font-size:18px}
.ctam .m .stat .s{color:#6b7280;font-size:14px;margin-top:4px}
.ctam .m .new h2{font-weight:900;font-size:34px;line-height:1.08;margin:22px 0 8px;color:var(--d)}
.ctam .m .li{display:flex;gap:14px;align-items:flex-start;border-top:1px solid rgba(0,0,0,.08);padding:12px 0;font-size:17px;line-height:1.35}
.ctam .m .li i{flex:none;width:26px;height:26px;border-radius:50%;background:var(--p);color:#fff;font-style:normal;font-weight:900;font-size:14px;display:grid;place-items:center}
.ctam .m .coup{background:var(--p);color:var(--pt);padding:42px 44px}
.ctam .m .cp{border:2px dashed currentColor;border-radius:18px;padding:18px 20px;margin-top:14px;text-align:center}
.ctam .m .cp .big{font-weight:900;font-size:38px;line-height:1.05}
.ctam .m .cp .what{font-size:14px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;margin-top:7px;color:var(--a)}
.ctam .m .qr{display:flex;gap:18px;align-items:center;margin-top:16px;background:#fff;color:#111;border-radius:16px;padding:14px}
.ctam .m .qrb{width:92px;height:92px;flex:none;background:repeating-conic-gradient(#111 0 25%,#fff 0 50%) 0 0/18px 18px;border:6px solid #fff;outline:3px solid #111}
.ctam .m .qr .tx{font-size:14px;line-height:1.4}
.ctam .m .exp{text-align:center;margin-top:14px;font-size:14px;letter-spacing:.14em;text-transform:uppercase;font-weight:800}
</style>
</head>'''
rep('</head>', CSS)

open(path, "w", encoding="utf-8").write(s)
print("patched")
