# Maya (support-chat) update for the redesign launch

Live now: **v25** (sha eea151b5bcb9, 2026-11-28). It covers:
- postcards are $1.50 each, none included;
- two-step check over $50/day of manual gifts;
- 7-day sign-out.

Staged: `support-chat.STAGED-redesign.ts` is v25 plus a "new in the dashboard" section:
- setup quiz;
- one-time offer codes;
- Support messages;
- AI Email Studio;
- Design Studio;
- new layout.

## Deploy it in the same sitting as the redesign
1. Download the live `support-chat`. If its sha is not 6a48921b40ee, re-apply the new section onto the live copy instead.
2. Copy the staged file to `supabase/functions/support-chat/index.ts`, deploy it, re-download it, and check the sha.
3. Ask 3 test questions: "how do offer codes work at my counter", "how do I contact support", "can the AI write my emails".
4. Update MISSION.md with the same features.
5. **If included postcards are switched on too** (see INCLUDED-POSTCARDS-RUNBOOK.md step 7), change the PLANS line and the "$1.50 each, none included" sentence to "N postcards/mo included, then $1.50 each".
