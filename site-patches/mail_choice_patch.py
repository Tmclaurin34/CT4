#!/usr/bin/env python3
"""Postcard + self-mailer made automatically from sign-up, and "What we mail" (PREVIEW, 2026-11-29).
Needs: auto_mailer, auto_mailer_catalog, postcard_photo, website_manage, calm_overview patches.

Owner: "make sure when businesses sign up with their website or instagram automatically do their
postcard and self mailer" + "what do someone do if they just want the self mailer as their postcards
and not the regular post cards" -> self-mailer price $2.50 (owner, 2026-11-29); postcard stays $1.50.

1. Sign-up: "Website or Instagram". A website is saved as before; an @handle or instagram.com link is
   remembered (Instagram needs the owner's own login, so the dashboard then asks them to Connect it).
2. Dashboard: the mail card designs BOTH pieces from the website / Instagram as soon as they land
   (no button). The first website read also saves the logo and brand color to the account when the
   account has none yet, so the mailed postcard matches.
3. "What we mail": Postcard (4x6, $1.50), Self-mailer (folded, with their photos, $2.50), or Both
   (owner, 2026-11-29: self-mailer for the best regulars, postcard for everyone else; still one mailed
   piece per customer). The card shows the chosen piece; under Both, two tabs show each with who gets it.
   Default: Postcard.
4. The win-back plan's mailed step (Start) uses that choice: the photo postcard design when a website
   photo exists, or the self-mailer.
Not live: mailing self-mailers (Postalytics) + charging $2.50, the photo postcard in the print engine,
and storing the choice on the account (today: this browser). See outputs/after-shopify-approval/
SELF-MAILER-RUNBOOK.md. Until then the live engine mails any of these as a $1.50 postcard.
Idempotent (MARK). Usage: python3 site-patches/mail_choice_patch.py <index.html>
"""
import sys

MARK = "/*ct-mail-choice*/"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)
for need in ("/* ct-auto-mailer */", "/* ct-postcard-photo */", "/*ct-site-manage*/", "/*ct-calm-overview*/"):
    if need not in s:
        sys.exit("missing prerequisite: " + need)


def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        sys.exit(f"anchor found {n} times (want {count}): {old[:90]}")
    s = s.replace(old, new)


# 1) Sign-up field: website or Instagram.
rep("""Business Website <span style="opacity:.5;text-transform:none">(optional, we'll use it to design your mail)</span>""",
    """Website or Instagram <span style="opacity:.5;text-transform:none">(optional, we'll design your postcard and mailer from it)</span>""")
rep('id="oWeb" value="${giftEsc(obWeb)}" placeholder="yourbusiness.com"',
    'id="oWeb" value="${giftEsc(obWeb)}" placeholder="yourbusiness.com or @yourhandle"')
rep("website:ctWebNorm(obWeb)", "website:ctObSite(obWeb)", count=2)

# 2) Calm Overview: show the mail card when they gave an Instagram handle too.
rep("if(site||window._ctShowMailer)return", "if(site||window._ctShowMailer||ctMcIgHandle())return")
rep("Optional: add your website for a welcome-back mailer", "Optional: add your website or Instagram and we&#39;ll design your postcard and mailer")

# 3) Mail card: title, no-website text, the choice, the postcard view.
rep("""<div style="font-weight:800;font-size:16px;color:#0F1115">Your welcome-back mailer</div>""",
    """<div style="font-weight:800;font-size:16px;color:#0F1115">'+ctMcTitle()+'</div>""")
rep("""Add your website and we\\'ll design a mailer for your regulars automatically, with your logo, colors, hours and photos.""",
    """'+ctMcNoSiteText()+'""")
rep("""'<span style="margin-left:auto;display:flex;gap:6px">'+sideBtn("outside","Outside")+sideBtn("inside","Inside")+'</span></div>'""",
    """(ctMcView()==="postcard"?"":'<span style="margin-left:auto;display:flex;gap:6px">'+sideBtn("outside","Outside")+sideBtn("inside","Inside")+'</span>')+'</div>'""")
rep("""+ctamConfirmBox()+'<div class="ctam-stage" id="ctamStage"><div class="ctam-scaler" id="ctamScaler">'+ctamRenderCat(CTAM.side)+'</div></div>'""",
    """+ctamConfirmBox()+ctMcChoice()+(ctMcView()==="postcard"?ctMcPostcardView():'<div class="ctam-stage" id="ctamStage"><div class="ctam-scaler" id="ctamScaler">'+ctamRenderCat(CTAM.side)+'</div></div>')""")

# 4) First website read: save logo + brand color when the account has none.
rep("if(d&&d.ok){CTAM.scan=d;", "if(d&&d.ok){CTAM.scan=d;ctMcSaveBrand(d);")

# 5) The plan's mailed step follows the choice.
rep('gift_name:"Mailed Postcard",gift_cost:1.5,campaign_type:"postcard",postcard_design:"bold",delivery_channel:"email",message:M.pc,cooldown_days:90}',
    'gift_name:(typeof ctMcGiftName==="function")?ctMcGiftName():"Mailed Postcard",gift_cost:(typeof ctMcPiece==="function"&&ctMcPiece()==="selfmailer")?2.5:1.5,campaign_type:"postcard",postcard_design:(typeof ctMcDesign==="function")?ctMcDesign():"bold",delivery_channel:"email",message:M.pc,cooldown_days:90}')

# 6) The code.
rep("function ctamCard(inner){", MARK + r'''
// "What we mail": postcard ($1.50), self-mailer ($2.50), or both (self-mailer for the best regulars,
// postcard for everyone else; one mailed piece per customer). Kept in this browser until the account field exists.
function ctMcPiece(){try{var v=localStorage.getItem("ct_mail_piece");return v==="selfmailer"||v==="both"?v:"postcard";}catch(e){return "postcard";}}
// Which piece the card is showing: under "Both" the owner can look at either.
function ctMcView(){var p=ctMcPiece();return p==="both"?(window._ctMcView==="postcard"?"postcard":"selfmailer"):p;}
function ctMcShow(v){window._ctMcView=v;ctamDraw();}
function ctMcGiftName(){var p=ctMcPiece();return p==="selfmailer"?"Mailed Self-Mailer":p==="both"?"Mailed Self-Mailer (best regulars) or Postcard":"Mailed Postcard";}
function ctMcIgHandle(){try{return localStorage.getItem("ct_ig_handle")||"";}catch(e){return "";}}
// Sign-up box: a website is saved as the website; an Instagram handle or link is remembered for Connect Instagram.
function ctObSite(v){
 var t=String(v||"").trim();
 var m=/^@([A-Za-z0-9._]{1,30})$/.exec(t)||/^(?:https?:\/\/)?(?:www\.)?instagram\.com\/([A-Za-z0-9._]{1,30})\/?(?:[?#].*)?$/i.exec(t);
 if(m){try{localStorage.setItem("ct_ig_handle","@"+m[1]);}catch(e){}return "";}
 return ctWebNorm(t);
}
function ctMcDesign(){var p=ctMcPiece();return p==="selfmailer"||p==="both"?p:((typeof ctamPostcardPhoto==="function"&&ctamPostcardPhoto())?"photo":"bold");}
function ctMcTitle(){var p=ctMcPiece();if(!CTAM.scan||p==="both")return "Your postcard and mailer";return p==="postcard"?"Your welcome-back postcard":"Your welcome-back mailer";}
function ctMcNoSiteText(){
 var h=ctMcIgHandle();
 return h?"You gave us "+ctamEsc(h)+" when you signed up. Tap Connect Instagram and we\'ll design your postcard and mailer from your photos, or add your website."
  :"Add your website and we\'ll design your postcard and mailer automatically, with your logo, colors, hours and photos.";
}
function ctMcChoice(){
 var p=ctMcPiece();
 var b=function(k,t,sub){var on=p===k;return '<button type="button" aria-pressed="'+on+'" onclick="ctMcSet(\''+k+'\')" style="flex:1;min-width:160px;text-align:left;padding:10px 14px;border-radius:14px;cursor:pointer;font:inherit;color:#0F1115;border:'+(on?'2px solid #0F1115':'1px solid #E7E8EB')+';background:'+(on?'#F6F7F9':'#fff')+'"><div style="font-weight:700;font-size:14px">'+t+'</div><div style="font-size:12.5px;color:#3A3F47;margin-top:2px">'+sub+'</div></button>';};
 return '<div style="margin:0 0 12px"><div style="font-size:12.5px;font-weight:700;color:#0F1115;margin-bottom:6px">What we mail</div><div style="display:flex;gap:8px;flex-wrap:wrap">'
  +b("postcard","Postcard","4×6 · $1.50 each")+b("selfmailer","Self-mailer","Folded, with your photos · $2.50 each")
  +b("both","Both","Self-mailer for your best regulars, postcard for everyone else")+'</div>'
  +(p==="both"?ctMcBothTabs():"")+'</div>';
}
// Under "Both": look at each piece, labelled with who gets it.
function ctMcBothTabs(){
 var v=ctMcView();
 var t=function(k,who,what){var on=v===k;return '<button type="button" aria-pressed="'+on+'" onclick="ctMcShow(\''+k+'\')" style="padding:6px 12px;border-radius:999px;cursor:pointer;font:inherit;font-size:12.5px;color:#0F1115;border:1px solid '+(on?'#0F1115':'#E7E8EB')+';background:'+(on?'#0F1115':'#fff')+';'+(on?'color:#fff':'')+'">'+who+': <b>'+what+'</b></button>';};
 return '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:10px">'+t("selfmailer","Best regulars","Self-mailer $2.50")+t("postcard","Everyone else","Postcard $1.50")+'</div>';
}
function ctMcSet(p){
 p=p==="selfmailer"||p==="both"?p:"postcard";
 try{localStorage.setItem("ct_mail_piece",p);}catch(e){}
 ctamDraw();
 if(typeof ctToast==="function")ctToast(p==="both"?"Saved. Your best regulars get the self-mailer ($2.50), everyone else the postcard ($1.50).":p==="selfmailer"?"Saved. We'll mail your self-mailer ($2.50 each).":"Saved. We'll mail your postcard ($1.50 each).","success");
}
function ctMcPostcardView(){
 var sc=CTAM.scan||{},bl=(typeof bizLock!=="undefined"&&bizLock)||{},demo=typeof DEMO!=="undefined"&&DEMO;
 var scLogo=(sc.logo&&(sc.logo.enhanced||sc.logo.url))||"";
 // The demo shows the website's own name, logo and color (its sample salon profile is not theirs).
 var color=(demo?(sc.colors||[])[0]:bl.brand_color)||bl.brand_color||(sc.colors||[])[0]||"#0B62D6";
 var logo=demo?scLogo:(bl.logo_url||scLogo);
 var biz=(demo?sc.business_name:bl.business_name)||bl.business_name||sc.business_name||"Your business";
 var des=(typeof ctamPostcardPhoto==="function"&&ctamPostcardPhoto())?"photo":"bold";
 var msg="{{first_name}}, it's been a while and we'd love to see you again. Come back soon!";
 return '<div style="max-width:560px">'+pcPreviewCard(des,color,logo,biz,msg).split("color:rgba(240,244,255,.4)").join("color:#3A3F47")+'</div>';
}
// The first website read fills in the logo and brand color the postcard prints with, only where the account has none.
async function ctMcSaveBrand(d){
 if(typeof DEMO!=="undefined"&&DEMO)return;
 if(typeof bizLock==="undefined"||!bizLock||typeof setBizFields!=="function"||!d||d.source==="instagram")return;
 var f={};
 var col=(d.colors||[])[0];if(!bizLock.brand_color&&/^#[0-9a-f]{6}$/i.test(col||""))f.brand_color=col;
 var lg=d.logo&&(d.logo.enhanced||d.logo.url);if(!bizLock.logo_url&&/^https:\/\//i.test(lg||""))f.logo_url=lg;
 if(!Object.keys(f).length)return;
 try{if(await setBizFields(f))Object.assign(bizLock,f);}catch(e){}
}
function ctamCard(inner){''')

open(path, "w", encoding="utf-8").write(s)
print("patched")
