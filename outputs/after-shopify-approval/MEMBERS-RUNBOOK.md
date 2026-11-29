# Subscription / membership businesses: ship after the Shopify review

Built 2026-11-29. Card feature removed the same day (owner: "that's just internal"): a failed card counts as still a member, and Clicktide reads no invoices or payment links (migration `20261129030000_member_no_card_failed.sql`).

## Already live (additive, nothing reads it yet)
- **Migration** `20261129020000_member_subscriptions.sql`:
  - `member_subscriptions` table (server-only).
  - `clicktide_member_status(user)`: server-only helper.
  - `clicktide_member_summary()`: owner + MFA, counts only.
  - Tested with throw-away data. Verdicts per person:
    - New card, or a re-signup matched by email/phone → **active**.
    - Old cancellation (over 180 days) → left out.
    - Check-ins late → **not_coming**.
- **Edge function `member-sync`**: reads Stripe subscriptions (Connect, read_only scope, trusted account rule).
  - Actions: `sync` (owner, 6 per hour), `sync_all` / `self_check` (cron key).
  - No cron is scheduled yet; the dashboard calls `sync` when its data is more than 6 hours old.
  - 0 Stripe businesses are connected today.

## Preview only
- `site-patches/member_card_patch.py`: the "Your members" card.
  - Demo: `?demo=1&members=1`, or a gym/studio business type.
  - Start installs 2 `Plan: Members ...` campaigns: cancelled, and paying but not coming in.

## To ship (in this order)
1. Download the live `campaign-runner` and check its sha against the repo copy. Then apply:
   `python3 outputs/after-shopify-approval/member_runner_patch.py <index.ts>`
   - Applies cleanly to both the live engine (fff615c8) and `campaign-runner.STAGED-included-postcards.ts`.
   - Tests: 10/10 in `mt_test.mts` (member triggers; generic win-back, anniversary and templates unchanged).
2. Deploy campaign-runner. Check its sha after the deploy and run `self_check`.
3. Put the members card on production: same patch as preview, on the production `index.html`.
4. Optional: a cron for `member-sync` `sync_all` (nightly). Note: `sync_all` orders by platform-sync's `last_synced_at`, which is fine for 25 or fewer Stripe businesses.
5. Maya and MISSION.md: explain members (cancelled / paying-not-coming / active) and that Clicktide never reads cards or payments.

## Known limits
- **Stripe only.** Square subscriptions, Shopify subscription apps and Mindbody memberships are not read yet.
- **"Paying, not coming" needs check-ins** (Clicktide QR); without them it never fires.
- **The rest of the Overview is still visit-based.** For a gym, the payments still feed the "Who's drifting" box. The engine patch keeps members out of the generic win-back sends, but the dashboard boxes still count them.
- **No discount in the cancelled message** (just "reply and we'll set you up again"). Owner decision still open.
