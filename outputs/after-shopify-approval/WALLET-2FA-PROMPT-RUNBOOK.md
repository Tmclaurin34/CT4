# Wallet 2FA prompt: dashboard side (ship after Shopify approves)

Owner decision 2026-11-28: "keep it preview until shopify approves".

## Already LIVE (owner-approved 2026-11-28)
- Server gate: more than $50 of MANUAL gift sends in 24 hours needs a two-step (aal2) session.
  - Migration `20261128200000_gift_spend_mfa_gate.sql`.
  - printify-fulfill-gift v49, gelato-fulfill-gift v20, customcat-fulfill-gift v20.
  - Shared code in `_shared/gift_spend_gate.ts`.
  - Exempt: Shopify-billed accounts (including the reviewer account 675f5e6d) and automatic campaign sends.
- How the live dashboard behaves today: the refused send shows the server's message, e.g. "...needs two-step verification. Turn it on in Settings → Security, then send again. Nothing was charged."
- Auth settings: password change needs an emailed code on sessions older than 24h; logins end after 7 days without use.

## Waiting for approval: `site-patches/gift_mfa_prompt_patch.py`
1. **Gift send, `mfa_required`:** asks for the authenticator code on the spot (mfaStepUp), keeps the stepped-up session and retries the same send once.
2. **Gift send, `mfa_setup_required`:** explains the rule and offers "Go to Security".
3. **Overview nudge:** "Protect your gift wallet" for website-billed owners with a wallet balance and no two-step. "Not now" hides it for 7 days. It never shows in demo mode or for Shopify-billed accounts.

Preview: https://c323f50b.clicktide-app.pages.dev (branch wallet-2fa-preview = live site + this patch).
The redesign copy `outputs/droplist-site/index.html` is already patched.

## Steps to ship
1. Download live index.html from clicktide-app.pages.dev. Don't use goclicktide.com: Cloudflare scrambles the email addresses on every request. Compare it with `clicktide-cloudflare-live/index.html`.
2. Patch a copy of the folder and check it:
   - `python3 site-patches/gift_mfa_prompt_patch.py <copy>/index.html`
   - `python3 scripts/security/apply_frontend_fixes.py <copy>/index.html --check` must report 0.
   - Run `node --check` on the inline scripts.
3. Tell the security session, re-check that live hasn't changed, deploy with CF_BRANCH=main, then verify the live hash.
4. Sync `clicktide-cloudflare-live/index.html`.

Note for the security script: the helpers sit just before `function shippingAddressComplete`. Don't move them next to `mfaStepUp`: idx-mfa-block needs that block to stay contiguous.
