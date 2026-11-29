# Customer-info scenario test (2026-11-29): gaps to fix after the Shopify review

Owner decision: wait until Shopify approves. Checked against the live database and code (no sends).
Result: 13 pass, 8 pass with caveats, 1 fails.

## Fix after approval (in this order)
1. **Lapsed businesses keep syncing.** platform-sync only skips free-audit users with no live subscription (`platform-sync/index.ts` ~1427-1450; the sync filter is `is_active=eq.true` only). A business that cancels or lets its trial lapse keeps pulling customer names, emails and phones every hour. Fix: skip a business unless its status is active, trialing or past_due, the same rule as the audit check.
2. **Shopify installs save no sign-up agreement.** Store `bcf3570f` (installed 2026-11-27) has no `legal_terms_accepted_at`. Website sign-ups since 2026-06-08 all have it. Fix: show and record the agreement (including the photo consent) on the first open from Shopify. This touches shopify-app / shopify-sso, which is the REVIEW FREEZE.
3. **Clover access isn't revoked on disconnect.** `revokeIfUnshared` (`platform-sync/index.ts` ~704-731) has Square, Stripe and Shopify branches only; the local token is still wiped. Revoke failures are only logged, `revoked_at` is stamped anyway, and nothing retries.
4. **No owner button to delete one customer.** Needed for privacy requests. Cascades are already in place, but `alerts`, `survey_responses` and `shipments` have no foreign key, so their rows could be left behind.
5. **Staff view log fails open.** `backoffice.html` `logView` catches the error and still shows the data. Fix: refuse to show the tab when logging fails.
6. **The "First visit" trigger wording would also hit regulars.** campaign-runner ~475 matches `first (purchase|visit|...)` and sends on `visits >= 1 && postActivation`, so it repeats every cooldown. No live campaign uses this wording. Fix: route it to the welcome rule, or require `visits <= 1`.

7. **Rhythm: changing habits.** The interval is the median of ALL gaps, so a customer who slowed down from weekly to every 3 weeks is flagged at risk too early (R16), and one who sped up from monthly to weekly gets no early warning (R17). Weigh recent gaps more. See `outputs/scenario-tests/RESULTS.md`.
8. **Rhythm: seasonal customers get off-season win-backs.** `seasonal_hint` is computed but campaign-runner never reads it (R15). Hold win-back until near their season, or send one "see you next season" note.

9. **Deleting a customer leaves their offer code open** (`offer_codes` has no foreign key to customers or campaigns). Close or delete their codes on delete.
10. **A name that is only spaces gives "Hi ,"** (`fillTemplate` trims after the fallback). 0 customers have this today.
11. **Display:** the plan card can say "+$0 extra profit", and the members card still shows (with "+0 kept") when every member is active. Hide it or say "All your members are active".

12. **Rhythm refresh speed at scale.** About 1.9 ms per customer, run hourly for every business inside a 110-second budget (10,000 customers = 19 s). Make the hourly refresh incremental. See `outputs/scenario-tests/ENGINE-TEST-REPORT.md`.
13. **Refunded or cancelled Shopify orders still add to `total_spent` and `visits`** (they're correctly kept out of the visit history). This inflates worth and "Spent $X".
14. **(Unverified) a refund sent as a negative-amount order counts as a visit.** Check whether Clover sends these.

15. **Maya quotes old gift prices** (~$1.58–$24.50; the live catalog is $7.99–$27.99) and says texts follow the business's time zone (the engine uses the customer's). Update `support-chat` SYSTEM (MAYA-UPDATE). Better: no fixed gift prices.

16. **Square: a customer attached only to the payment is missed** (the sale is treated as anonymous). Fall back to `order.tenders[].customer_id`. Proven in the Square sandbox.
17. **Square: fully refunded sales still count as a visit and full spend.** Use the net amount (`return_amounts`), and mark fully refunded orders as void. Proven in the Square sandbox.

18. **Businesses with more than one location.** Save each sale's location, pick each customer's home location (most visits, recent visits counting more → check-in QR → nearest to their address → else list every location), and mail and text from that location. Offers work everywhere, and win-back timing covers all locations. **Never send a customer to a location in another area:** someone who uses one location only hears about that one. Full plan: `MULTI-LOCATION-PLAN.md`.

19. **Website reader wording** (`site-brand-scan`): a typo or an unregistered address returns "That website address isn't allowed." The preview card already rewords it (`site-patches/website_error_wording_patch.py`); make the server say "We couldn't find that website" too, so every screen matches.

20. **Typos use up website previews.** `site-brand-scan` writes the `site_scan_log` row (the count behind "5 per hour in the demo / 10 per day signed in") **before** it checks that the address exists (`hostIsPublic`, timeouts). A prospect who mistypes 3–4 times gets "You've reached the limit for website previews" for an hour. *Fix:*
    - Run the address checks (valid address, public host, DNS answers) **before** counting.
    - Count only scans that actually reached a website.
    - Make the limit message friendlier: "You've tried 5 websites this hour. Try again at 3:15pm, or sign up to keep going."

21. **Track every cost automatically, per business.** Today the costs are unit price × expected usage (`outputs/pricing/clicktide-cost-model.xlsx`). Record what each paid call really costs:
    - **New `cost_ledger` table** (server-only): business, service, units, estimated $ and time.
    - **Write to it from every paid call:**
      - campaign-runner: email (Resend), text (Twilio segments), postcard (Lob).
      - support-chat: Maya tokens.
      - site-brand-scan: website reads, including demo and prospect reads.
      - instagram-connect: imports.
      - ai-proxy, ai-email-writer, ai-suggest-campaigns: tokens.
      - photo-enhance: Cloudinary.
      - gift-address / validate-address: Google checks.
      - a2p-register: texting registration fees.
    - **Back office "Cost vs. revenue" per business:** monthly cost, plan price, margin, flagged when a business costs more than it pays.
    - **Feed the real numbers back into the spreadsheet** to set prices.
    - **Quick win:** move ai-proxy ("Write with AI") from Claude Haiku 4.5 to Haiku 5.5, about 90% cheaper per draft.

22. **Scale price is now $349 (owner decision 2026-11-29; was $449).** The preview pages and the cost model are updated. Still at $449, all live or under review:
    - **Stripe:**
      - Create a new $349/mo Scale price and put its id in `STRIPE_PRICE_IDS` (index.html), `create-checkout-session` and `stripe-webhook` (plan mapping).
      - **Until then, checkout charges $449 even where the preview shows $349.**
    - **Shopify Partner Dashboard Scale plan:** REVIEW FREEZE, so change it only after approval.
    - **Live site:** `index.html`, `free-pos-audit.html`, `demo/free-pos-audit-walkthrough.html`, and the price in the FAQ data.
    - **Maya:** the `support-chat` SYSTEM prompt says $449.
    - **Billing policy and Terms**, if they name prices.
    - **Existing Scale subscribers, if any:** move them to $349 (it's a price cut).

23. **Switch on the win-back autopilot.** The database side is installed but not running; the dashboard side is on the preview only.
    - Runbook: `outputs/winback-autopilot/RUNBOOK.md`.
    - Steps: a few days in test mode, then the hourly cron at :45, reminder and "needs attention" emails, publish `site-patches/autopilot_strip_patch.py`, update Maya.

24. **Postcard or self-mailer, designed at sign-up** (owner, 2026-11-29). The self-mailer is $2.50 and the postcard stays $1.50. It's on the preview only.
    - Launch steps are in `outputs/after-shopify-approval/SELF-MAILER-RUNBOOK.md`: store the choice on the account, Postalytics self-mailer printing, the $2.50 wallet charge, the photo postcard in print, copying website logos into storage, Instagram right after sign-up, and the wording.

25. **Security follow-ups from the 2026-11-29 review** (the owner asked "how do we make sure it's secure"):
    - **Live site:** apply `site-patches/safe_color_patch.py` to the production index, together with the redesign. The live postcard preview still puts the brand color into the page unchecked. Nothing is exploitable today: all 11 saved colors are real color codes, and the website reader only outputs `#rrggbb`.
    - **Database guard: already in place.** `clicktide_brand_color_hex` (from migration `20261128053754 clicktide_brand_color_font`) accepts only `#rrggbb` or no color. Tested 2026-11-29 in a rolled-back block: real color and no color accepted; the attack string, "red" and empty text rejected.
    - **Older advisor warning (needs the owner's OK):** `clicktide_is_staff` can be called by logged-out visitors. It answers "no" for them, but revoking anon access is tidier. Check the back office still works afterwards.
    - **Website logos** saved by the mail card: copy them into the `logos` bucket (also in SELF-MAILER-RUNBOOK step 5).
    - **Not ours to change:** `pg_net` sits in the public schema (Supabase's own warning, existing since the start).

26. **Fewer included texts** (owner decision 2026-11-29: "lets make texts less for scale and growth"). Local stays at no texting.
    - New allowances: Growth **500**/mo (was 1,500), Scale **1,000**/mo (was 5,000). Extra texts stay **$0.05** each.
    - Worst-case margin: Growth 75% → 83%, Scale 68% → 86%.
    - **Live places to change, all at once:**
      - `PLAN_SMS_LIMITS` in `campaign-runner` and `send-customer-sms`
      - live `index.html` plan cards and FAQ, and `free-pos-audit.html`
      - the Shopify app listing plan descriptions (review freeze until approved)
      - Maya's prompt and MISSION.md
    - **Existing Growth/Scale subscribers, if any:** keep their old allowance until renewal, or tell them first. **Owner decides.**
    - **Before switching:** add the usage meter (75% / 90% / 100% warnings) so owners aren't surprised.

## Known and acceptable for now
- **Shopify `customers/data_request`:** support gets an email with SQL to run by hand (30-day deadline).
- **Old unsubscribe links:** links sent before the per-business change opt the person out of every business (deliberate).
- **Check-in duplicates:** a check-in from someone saved only by email creates a second customer. Today there are 0 duplicates by phone or email.
- **Email-only messages ignore quiet hours** (by design). Transient bounces are ignored.
- **A gift held for a missing address counts toward the 3 win-back touches.**
