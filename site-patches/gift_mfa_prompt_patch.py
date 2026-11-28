#!/usr/bin/env python3
"""Dashboard side of "2FA before big wallet spending" (2026-11-28).

The server (printify/gelato/customcat-fulfill-gift + clicktide_gift_spend_gate) refuses a manual
gift send once more than $50 of manual gifts went out in 24 hours, unless the session passed
two-step verification. This patch makes the dashboard handle that:
  * code "mfa_required": asks for the authenticator code right there (mfaStepUp), keeps the
    stepped-up session, and retries the same send once.
  * code "mfa_setup_required": explains, and offers to open Settings (Security card).
  * Overview: a small "protect your gift wallet" nudge for website-billed owners who have a
    wallet balance and no two-step verification yet (dismissible for 7 days).

PREVIEW ONLY until the Shopify review is done (owner: "keep it preview until shopify approves").
Usage: gift_mfa_prompt_patch.py <index.html>   (idempotent; anchored replaces, exits if an anchor moved)
"""
import sys, pathlib

MARK = "/* ct-gift-mfa-prompt */"

HELPERS = MARK + r"""
// Overview nudge: website-billed owners with money in the gift wallet and no two-step yet.
function ctMfaNudgeSlot(bal){
  if(DEMO||!S||!S.token||!(Number(bal)>0))return "";
  try{if(typeof isShopifyBilling==="function"&&isShopifyBilling())return "";}catch(e){}
  var off=Number(localStorage.getItem("ct_mfa_nudge_off")||0);
  if(off&&Date.now()<off)return "";
  setTimeout(ctMfaNudgeFill,0);
  return '<div id="ctMfaNudge"></div>';
}
async function ctMfaNudgeFill(){
  var el=document.getElementById("ctMfaNudge");if(!el)return;
  try{
    var x=await mfaFetch(SU+"/auth/v1/user");
    if(!x.r.ok||mfaTotp(x.d.factors))return;
  }catch(e){return;}
  el=document.getElementById("ctMfaNudge");if(!el)return;
  el.innerHTML='<div class="dc" style="margin-bottom:14px;border-color:rgba(214,48,49,.35)">'
    +'<div class="dct" style="color:#101215">Protect your gift wallet</div>'
    +'<div style="font-size:13px;color:#3A3E45;margin-top:4px;line-height:1.55">Turn on two-step verification so nobody else can spend your wallet, even with your password. Sending more than $50 of gifts in a day already needs it.</div>'
    +'<div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap">'
    +'<button class="btn btn-gold" style="padding:9px 18px" onclick="scr=\'dash\';dpg=\'settings\';R();">Turn on two-step</button>'
    +'<button class="btn btn-outline" style="padding:9px 18px" onclick="localStorage.setItem(\'ct_mfa_nudge_off\',String(Date.now()+7*864e5));var n=document.getElementById(\'ctMfaNudge\');if(n)n.innerHTML=\'\';">Not now</button>'
    +'</div></div>';
}
"""

SEND_OLD_START = "  const res=await fetch(`${FN}/${_endpoint}`,{\n"
SEND_NEW_START = "  const _gsend=()=>fetch(`${FN}/${_endpoint}`,{\n"

SEND_OLD_END = "  const data=await res.json();\n  if(!res.ok){throw new Error(isShopifyBilling()&&/insufficient gift wallet/i"
SEND_NEW_END = """  let res=await _gsend();
  let data=await res.json().catch(()=>({}));
  // 2FA before big spending: more than $50 of manual gifts in 24h needs a verified session.
  // Nothing was claimed or charged when the server answers with these codes.
  if(!res.ok&&data&&data.code==="mfa_required"&&S&&S.token){
    const up=await mfaStepUp(S.token,null,"Confirm it's you","You've sent more than $50 of gifts today. Enter the code from your authenticator app to keep sending.");
    if(!up)throw new Error("Gift not sent: your two-step code is needed. Nothing was charged.");
    saveSession(up);
    res=await _gsend();data=await res.json().catch(()=>({}));
  }
  if(!res.ok&&data&&data.code==="mfa_setup_required"){
    if(await confirmModal({title:"Turn on two-step verification",message:String(data.error||"Sending more than $50 of gifts in a day needs two-step verification."),okText:"Go to Security"})){scr="dash";dpg="settings";R();}
    throw new Error("Gift not sent. Nothing was charged.");
  }
  if(!res.ok){throw new Error(isShopifyBilling()&&/insufficient gift wallet/i"""

# The Overview line that shows the money cards (live: paidBanner+moneyHtml+...; redesign preview:
# paidBanner+(spOverviewCard...)+moneyHtml+...). The nudge goes right after the billing banner.
OVERVIEW_TAIL = "+moneyHtml+(_won>0?wonHtml+revealHtml"
OVERVIEW_HEAD = "innerHTML=paidBanner+"

# Helpers go just after the gift-send function, outside the security script's idx-mfa-block
# (which must stay one contiguous block around mfaStepUp).
HELPERS_BEFORE = "function shippingAddressComplete(a){"


def main(path: str) -> None:
    p = pathlib.Path(path)
    s = p.read_text(encoding="utf-8")
    if MARK in s:
        print(f"{path}: already patched")
        return
    for old, n in ((SEND_OLD_START, 1), (SEND_OLD_END, 1), (OVERVIEW_TAIL, 1), (HELPERS_BEFORE, 1)):
        got = s.count(old)
        if got != n:
            sys.exit(f"{path}: expected {n} of {old[:50]!r}, found {got} - nothing written")
    t = s.index(OVERVIEW_TAIL)
    h = s.rfind(OVERVIEW_HEAD, 0, t + 1)
    if h < 0 or "\n" in s[h:t]:
        sys.exit(f"{path}: Overview line not found - nothing written")
    h += len(OVERVIEW_HEAD)
    s = s[:h] + "ctMfaNudgeSlot(bal)+" + s[h:]
    s = s.replace(SEND_OLD_START, SEND_NEW_START)
    s = s.replace(SEND_OLD_END, SEND_NEW_END)
    s = s.replace(HELPERS_BEFORE, HELPERS + HELPERS_BEFORE)
    p.write_text(s, encoding="utf-8")
    print(f"{path}: patched")


if __name__ == "__main__":
    main(sys.argv[1])
