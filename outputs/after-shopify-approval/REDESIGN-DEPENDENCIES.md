# Before the redesign (outputs/droplist-site) goes live

The redesign's plan quiz and demo describe things that must be real on launch day:

1. **Gift budget + "who gets your gifts" ranking** (quiz question + results card, demo Gifts page).
   Real accounts need Gift Intelligence phases 1–3 (outputs/gift-intelligence/scope.md, priority rule
   updated 2026-11-28): candidate RPC, recommendation queue filling the monthly budget by
   yearly value × chance to come back, holdout 1 in 5, owner approves each gift.
   If it isn't built yet, remove the giftBudget question and the "Who gets your gifts" card
   (site-patches/gift_budget_ranking_patch.py) before publishing — don't ship the claim without the engine.
2. **Quiz answer → saved gift budget**: SPQ.giftBudget must be written to the business row when the plan installs.
3. **Demo sign-up (?demo=signup)** is safe to ship as is (no network writes).
4. **Typed business type ("Other")**: sign-up now lets any category pick "Other" and type their type
   (site-patches/biz_type_other_patch.py). Today only `business_type="other"` is saved; the typed text
   (obOther) is kept in the browser only. Add a column (e.g. `business_type_other text`, owner-editable,
   escaped on display) and include it in the sign-up profile insert so the business's own type is kept.
