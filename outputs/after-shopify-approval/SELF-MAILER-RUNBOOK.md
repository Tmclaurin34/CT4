# Postcard or self-mailer: what's built, and what the launch needs

Owner decisions (2026-11-29):
- Sign-up with a website or Instagram automatically designs the business's postcard AND self-mailer.
- A business can choose to mail the self-mailer instead of the regular postcard.
- Prices: **self-mailer $2.50 each**, postcard stays $1.50.

## Built (preview only): `site-patches/mail_choice_patch.py`

- **Sign-up:** the box is now "Website or Instagram". A website is saved as before. An `@handle` or instagram.com link is remembered, and the dashboard asks the owner to Connect Instagram, because Instagram needs the owner's own login.
- **Dashboard:** the mail card designs both pieces as soon as the owner lands, with no button. The first website read also saves the logo and brand color to the account, but only when the account has none yet. That way the mailed postcard matches the design.
- **"What we mail":**
  - **Postcard:** 4×6, $1.50, shown front and back with the website's best photo.
  - **Self-mailer:** folded, $2.50, shown with Outside and Inside views.
  - Postcard is the default.
- **The win-back plan's mailed step (Start)** follows the choice.
  - Postcard: `postcard_design` = `photo` when a website photo exists, otherwise `bold`.
  - Self-mailer: `postcard_design` = `selfmailer`, `gift_name` "Mailed Self-Mailer", `gift_cost` 2.5.
- **Today the live engine mails all of these as a $1.50 Modern postcard.** It prints any design it doesn't know as Modern.

## "Both" (owner, 2026-11-29)

A third choice: the **self-mailer for the best regulars, the postcard for everyone else**. Each customer still gets one mailed piece per time they slip away, which keeps the 3-touches rule. On the preview, Start saves `postcard_design` = `both` and `gift_name` "Mailed Self-Mailer (best regulars) or Postcard".

**Engine rule at launch:** a slipping customer gets the self-mailer when both of these are true. Otherwise they get the postcard.
- **They're a best regular:** in the top 20% of the business's customers by yearly value (average visit × 365 ÷ their own rhythm), with 3 or more visits.
- **It's worth it:** the $2.50 passes the spending rule, meaning spend ≤ chance × their 90-day worth × ½.

The owner sets nothing; the engine decides per customer. The monthly results line should report each piece separately (sent, came back, cost).

## Budget at sign-up (preview, 2026-11-29)

`outputs/website-redesign/signup-preview.html`, budget step: "What we mail" (Postcard / Self-mailer / Both) changes the budget.
- About 40% of the covered customers get a mailed piece.
- **Postcards:** the plan's included postcards are used first, then $1.50 each.
- **Self-mailers:** $2.50 each, with none included.
- **Both:** the best regulars (top 20% of the eligible list) get the self-mailer and the rest get postcards.
- **Assumption:** a self-mailer brings back the same share of customers as a postcard. No lift is assumed until real results exist.
- **Sample salon (Growth, Recommended):** Postcard $100 budget, pays $219/mo · Self-mailer $185, $304/mo · Both $130, $254/mo.

## Launch steps (after Shopify approves)

1. **Store the choice on the account.** Today it lives only in the owner's browser (`ct_mail_piece`). Add `clicktide.mail_piece text not null default 'postcard' check (mail_piece in ('postcard','selfmailer','both'))`, owner-writable, and have the card read and write it instead of localStorage.
2. **Self-mailer printing (Postalytics):**
   - **Why Postalytics:** Lob only does self-mailers on its Enterprise plan. Postalytics' published price is $1.531 for a 17.75×9 tri-fold sent First Class on the free plan, and `POSTALYTICS_API_KEY` is already saved in Supabase.
   - **Before building:** ask the owner to confirm the plan and the paper (80# gloss).
   - **Engine:** in campaign-runner, add a `selfmailer` branch that renders the same catalog design the card shows (outside and inside panels) as print-ready PDF or HTML at Postalytics' self-mailer size. Send it through the Postalytics API with the touch's idempotency key, and record `campaign_sends` channel `selfmailer`.
3. **Charge $2.50:** debit the wallet through `clicktide_wallet_apply` before sending, the same way as postcards, and refund on a clear failure.
   - This is a billing change, so ask before touching anything related to the wallet ledger.
   - Add `selfmailer` = 2.50 next to the postcard price constant, and to the cost model (`outputs/pricing`): cost $1.531, price $2.50, about 37% profit after the top-up card fee.
4. **Photo postcard in print:** deploy the staged runner change and migration in `outputs/after-shopify-approval/postcard-photo/` (`campaigns.postcard_photo_url`) so the printed postcard uses the same photo.
5. **Logo from a website:** the saved `logo_url` points at the business's own site or a sharpened Cloudinary copy. Before launch, copy it into the `logos` bucket, the same way uploads work, so it can't break if their site changes.
6. **Instagram at sign-up:** when a handle was given, show the Connect Instagram step right after sign-up (Meta login), not only on the dashboard.
7. **Wording live:** pricing pages, the FAQ, Maya and MISSION.md say "Postcard $1.50 or self-mailer $2.50".

## Preview

https://733d938e.clicktide-app.pages.dev/?demo=1. Under the monthly note, tap "Add", enter a website, and switch between Postcard and Self-mailer. Double-click either piece to flip it (postcard: front/back; self-mailer: outside/inside; `site-patches/mail_flip_patch.py`).
