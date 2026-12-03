# Spend-tiered win-backs

*Draft spec, 2026-12-03. Not implemented. Owner idea: "the only thing worse than a
$1,000 offer to a $100 budget is a $100 offer to a $1,000 budget."*

---

## The problem, in the code as it ships today

The Win-Back Playbook installs three campaign rows (`index.html:3570-3572`):

| Step | Trigger | Type | Cost |
|---|---|---|---|
| Day-14 friendly text | `14-day inactive` | `message_only` | $0 |
| Day-30 postcard | `30-day inactive` | `postcard` | ~$1.50 |
| Day-45 thank-you gift | `45-day inactive` | `physical_gift` | wallet |

Every drifting customer gets the same three touches in the same order at the same cost,
whether they spent $180 with the business last year or $6,400. The rhythm engine already
decides *when* someone is drifting against their own pace — but *what* they're worth is
never consulted once a campaign fires.

Two facts make this a gap rather than a design choice:

1. **The number already exists.** `clicktide_customer_intelligence`
   (`supabase/migrations/20261127140000_customer_intelligence.sql:35`) computes `v_big`
   — the 75th percentile of this business's customer spend — and uses it to word the
   suggested next step ("a gift or postcard for high-value customers at risk"). The
   Customer Intelligence page *advises* value-aware action. Campaigns can't take it.
2. **Half the gate is already built.** `campaigns.min_spend` is a spend floor, enforced
   at `supabase/functions/campaign-runner/index.ts:1863`. There is no ceiling, so today
   a spend-gated campaign can only be stacked *on top of* the standard playbook, never
   substituted for it — which means tiering is impossible to configure, not merely absent.

Net effect: the salon chasing a $6,400 client with a $1.50 postcard on day 30, and a
$40 mug on day 45 — two weeks after that client has already booked somewhere else.

## The design

**Value tiers come from the business's own spend distribution, not fixed dollar amounts.**
A $6,400 customer is a whale at a café and unremarkable at an auto shop. Reuse the
percentile the intelligence page already computes:

| Tier | Spend band | Playbook |
|---|---|---|
| **Light** | below p50 | Digital reward code only, day 14. One touch, no wallet cost. |
| **Standard** | p50 – p75 | Today's playbook, unchanged: text → postcard → gift. |
| **Top** | p75 and above | Gift first, day 14. Postcard day 21. Text day 30 if still gone. Better gift. |

The Top track inverts the ladder on purpose. The current order is cheapest-first, which
is right when you don't know what someone is worth and wrong when you do: by day 45 a
high-value regular has had six weeks to form a new habit somewhere else. Spend the money
while it can still change the outcome.

The Light track is the other half of the same argument and the part that pays for it —
a wallet-funded mug to a once-a-year $40 customer is the $1,000 offer to the $100 budget.
Digital codes cost nothing and only cost the discount if the customer actually returns.

### Changes required

1. **Schema** — `campaigns.max_spend real default 0` (0 = no ceiling). Additive, one
   column, matching `min_spend`'s existing shape and default.
2. **Runner** — one condition beside the `min_spend` check at `campaign-runner/index.ts:1863`:
   skip when `max_spend > 0 && total_spent >= max_spend`. Half-open bands, so a customer
   sitting exactly on a boundary lands in exactly one track.
3. **Tier resolution** — an RPC returning this business's p50/p75 spend, factored out of
   the percentile already inside `clicktide_customer_intelligence` so both read one source.
   Recomputed on install and when the owner edits the playbook; *not* live per send, or a
   customer could drift between tracks mid-episode.
4. **Playbook installer** (`index.html:3566-3575`) — install the tracks with `min_spend` /
   `max_spend` filled from (3), named so the owner can read them at a glance:
   `Playbook (top customers): Day-14 gift`, `Playbook: Day-30 postcard`, etc.
5. **UI** — one toggle on the playbook card: *"Match the gesture to what the customer is
   worth."* On by default for new installs; existing playbooks keep running untouched until
   the owner opts in. The campaigns list already shows each row's trigger and gift, so a
   tiered playbook stays legible without a new screen.

### Guardrails that already hold, and keep holding

Tiering multiplies campaign rows, which is where spam risk would normally come from. The
runner's existing per-customer limits make that safe without new logic:

- `WINBACK_MAX_TOUCHES = 3` and `WINBACK_MIN_GAP_DAYS = 7` (`campaign-runner/index.ts:42-43`)
  cap touches per drift episode across *all* campaigns, so overlapping bands can't produce
  a fourth touch even if the bands are misconfigured.
- One touch per campaign per drift episode (`index.ts:1875-1879`).
- Any visit stops all future sends. Unhappy customers (1–2 stars) get `message_only` only.
- Gift and postcard spend still passes the existing wallet spend gate
  (`_shared/gift_spend_gate.ts`) and standing-permission rule. **Tiering changes who gets
  the expensive gesture — it must not raise any business's total spend ceiling by itself.**
- The autopilot's money-losing-step pause (`20261129040000_winback_autopilot.sql`) applies
  per campaign, so a Top track that doesn't pay for itself gets paused like any other step.

### Mission constraints this has to respect

- **"A discount is a transaction. A gift is a relationship."** The Light track is codes and
  the Top track is gifts, which is consistent — but it does mean the lowest-value customers
  only ever get transactions. Worth watching; it's defensible because the alternative is
  that they get nothing at all once an owner sees the wallet bill.
- **Never annoy the owner's customers.** Three touches max, unchanged.
- **Honest numbers.** No "VIPs visit 3× more often" claims in the UI copy — the AI
  suggestion at `index.html:4105` already says that, and it isn't sourced.
- **Money needs a yes.** The Top track sends a *more expensive* gift earlier. That must be
  shown as a dollar figure at install, not discovered in the wallet ledger later.

## Why this is worth building before the pricing tier

Recovering one p75+ customer moves the dashboard's "about $X recovered" number more than
twenty bottom-tier recoveries — and that number is the only thing an owner looks at when
deciding whether to renew. Tiering also turns the wallet from a cost the owner watches
nervously into a lever they aim.

## Open decisions

1. **p50/p75, or top-decile only?** p75 is already computed and used for advice.
   A 10% Top band is closer to the whale thesis and spends less.
2. **Does the Top track get a different *gift*, or the same gift sooner?** Different and
   better is the stronger version, but it needs a second `gift_catalog_id` choice at install
   — more setup friction on the step that already asks the most of the owner.
3. **New businesses have no spend distribution yet.** Fall back to one standard track until
   the rhythm engine has data, same as `interval_source` does for one-visit customers?
4. **Light track on by default, or opt-in?** Moving someone from a mug to a discount code
   is a downgrade an owner should probably choose deliberately.
