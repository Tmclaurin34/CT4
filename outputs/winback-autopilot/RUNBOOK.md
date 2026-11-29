# Win-back autopilot: what's built, and how to switch it on

Built 2026-11-29. Owner: "build autopilot".

The database side is **installed but not running**. No job calls it yet. The dashboard side is on the preview only.

## What it does (hourly, once switched on)

`clicktide_autopilot_tick(true)` goes through every business and:

1. **Learns visit rhythms right after the first sync.** Without it, the plan card waits for the nightly 06:30 UTC job, so a new owner could see an empty dashboard for up to a day.
2. **Tracks where the business is:** `waiting_for_data` → `ready` → `running`, and `paused` when the owner pauses everything.
   - "Running" means the owner tapped Start. The autopilot finds that from the active `Playbook:` / `Plan:` / `Welcome Journey:` campaigns.
   - **It never creates or switches on a campaign itself.** That keeps the Shopify listing promise: nothing is sent until you switch a campaign on.
3. **Flags a broken sales-system connection:** disconnected, failing (error or 3+ failures), or silent for 26+ hours. A red banner tells the owner to reconnect, so customers who already came back don't get win-back messages.
4. **Reminds an owner whose plan is ready but not started.** Once after 3 days, once after 7, then it stops.
   - **Not wired yet:** delivery. Today the reminder is only written to the log.
5. **Pauses a losing PAID step** (postcard or mailed gift).
   - **When it judges a step:** only after 15+ customers got it and at least 21 days have passed.
   - **The test:** if (customers who came back within 45 days, minus the 8% who would have come back anyway) × average visit × business-type margin is less than what the step cost, the step is paused.
   - **What it never does:** pause messages, or raise spending.
6. **Writes a monthly review** in plain numbers (only when something went out that month).

Everything it does goes to `autopilot_log` in plain words. Owners read their own log with `clicktide_autopilot_status()` (owner only, two-step-login aware).

## Proof

- **Scenarios:** `outputs/scenario-tests/autopilot_scenarios.sql`, results in `autopilot_results.txt`. All pass:
  - test mode changes nothing
  - rhythms learned at first sync, then plan ready
  - 2 reminders, then it stops
  - Start detected
  - the losing postcard step is paused and the winning gift step is kept
  - monthly review
  - connection broken, then fixed
  - owner pause and resume
  - one owner can't see another's log
- **Real accounts, test mode (2026-11-29):** 9 businesses checked. No false "started" notes, no empty reviews, nothing would be paused.

## Switch on (after Shopify approves)

1. **Watch a few days in test mode first.** Schedule `select public.clicktide_autopilot_tick(false)` hourly at :45 and read `autopilot_log`.
2. **Go live:**
   ```sql
   select cron.schedule('clicktide-autopilot', '45 * * * *', $$select public.clicktide_autopilot_tick(true)$$);
   ```
   Minute :45 is after platform-sync (:40) and before the next campaign-runner run (:00).
3. **Wire up reminders.** Send `kind = 'reminder'` rows (not `dry_run`) to the owner by email, using the email-deliverability template, and text the owner when they've agreed to owner texts.
4. **Wire up "needs attention".** Send the same email/text when `needs_attention` first appears, and add it to the back office Support inbox.
5. **Publish the dashboard:** apply `site-patches/autopilot_strip_patch.py` to the production index. Coordinate with the security session and run `apply_frontend_fixes.py --check`.
6. **Update Maya + MISSION.md:** what autopilot does, that it never raises spending, and that a paused step can be turned back on in Campaigns.
7. **Clear the test rows:** `delete from autopilot_log where dry_run;`

## Preview

https://4c50c285.clicktide-app.pages.dev/?demo=1

- The Overview shows "What autopilot did" under "Your plan is running": one short line per entry (for example "Paused gift step: cost $180, brought $0"), with the full sentence on tap. The sample history matches the demo's own 30-day numbers ($612, 3 back).
- To see the red banner in the demo, run `CTAP.d.state.needs_attention="sync_failing";ctApPaint()` in the browser console.
