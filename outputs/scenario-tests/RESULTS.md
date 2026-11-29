# Clicktide scenario tests: Claude's own list (2026-11-29)

**Result: 39 of 39 pass.** Nothing was saved, nothing was sent, and no live code changed.

How each group was run:
- **Database scenarios** ran in one throw-away transaction (`db_scenarios.sql`, which ends with a deliberate rollback). Afterwards the checks found 0 test customers, 0 test 2-step factors and 0 test wallet rows left.
- **Live probes** were fake or broken requests to the real public endpoints. Each was checked for "refused / no change".
- **Demo** was run on the preview (dde2b4e7) with a monitor on every network call.

## A. One business trying to get at another (security)
| # | Scenario | Result |
|---|---|---|
| A1 | Owner reads another business's customers | PASS: 0 rows |
| A2 | Owner edits another business's customer | PASS: 0 changed |
| A3 | Owner creates a campaign inside another business | PASS: refused |
| A4 | Owner gives themselves the Scale plan / "active" | PASS: stays Growth/trialing |
| A5 | Owner adds $500 to their own wallet | PASS: refused |
| A6 | Owner reads POS connection keys | PASS: refused |
| A7 | Owner deletes another business's customers | PASS: 0 deleted |
| A8 | 2-step on, signed in WITHOUT the code | PASS: plan data and all customers refused |
| A9 | 2-step on, signed in WITH the code | PASS: works (61 customers) |
| A10 | Signed-out visitor asks for member numbers | PASS: refused |

## B. Money
| # | Scenario | Result |
|---|---|---|
| B1 | Gift costs more than the wallet holds | PASS: refused (insufficient_funds), balance unchanged |
| B2 | The same $25 top-up arrives twice (retry) | PASS: counted once |
| B3 | A "debit" that would add money | PASS: refused (invalid_amount) |

## C. Each customer's own rhythm
| # | Scenario | Result |
|---|---|---|
| C1 | Weekly regular, 3 weeks away | PASS: at risk |
| C2 | Every-3-months regular, 3 weeks away | PASS: healthy, not chased |
| C3 | One-visit customer, 2 months away | PASS: no personal rhythm, so not chased by default |
| C4 | Came back after a win-back message | PASS: recovered, credited to win-back |
| C5 | Customer scans in twice the same day | PASS: one visit |
| C6 | Regular who never left | PASS: healthy |

## D. Fake or broken requests to the live site
| # | Scenario | Result |
|---|---|---|
| D1 | Fake check-in without the bot check | PASS: refused, no customer created |
| D2 | Check-in page for a made-up business | PASS: not found |
| D3 | Check-in with a broken business id | PASS: invalid link |
| D4 | Forged unsubscribe link | PASS: "Link not valid", nobody unsubscribed |
| D5 | Address form with a made-up token | PASS: not valid |
| D6 | Redeem an empty offer code | PASS: not found |
| D7 | Start a send run without permission | PASS: 401 |
| D8 | Force a POS sync without login | PASS: 401 |
| D9 | Send a customer email without login (full request) | PASS: login required |
| D10 | Send a customer text without login (full request) | PASS: refused |
| D11 | Fake Shopify webhook (bad signature) | PASS: 401 |
| D12 | Fake Stripe webhook (bad signature) | PASS: 401 |
| D13 | Connect Instagram without login | PASS: 401 |
| D14 | Instagram return with a fake state | PASS: back to the site with ?ig=error |
| D15 | Public key reads customers | PASS: denied |
| D16 | Public key reads business billing | PASS: denied |
| D17 | Public key reads POS keys | PASS: denied |
| D18 | Public key adds a customer | PASS: denied |

## E. Demo mode
| # | Scenario | Result |
|---|---|---|
| E1 | Browse the demo (5 pages) | PASS: 0 calls to the real database |
| E2 | Tap Start on the demo members card | PASS: nothing saved (0 member campaigns in the database) |

## Not tested (on purpose)
- Real sends of email, text, postcard or gift.
- A real Stripe or Shopify event.
- Load with 10,000+ customers.
- Anything that changes live data.

# Customer-rhythm scenarios (2026-11-29, `rhythm_scenarios.sql`)

23 made-up customers on the test business, in one throw-away transaction (0 left behind).
**20 match what a business owner would expect. 1 was my expectation being too strict. 3 are real issues.**

| # | Customer | Expected | Clicktide says | Their thresholds |
|---|---|---|---|---|
| R1 | Weekly, 5 days away | on schedule | PASS: healthy | late after 10.5d, at risk after 17.5d |
| R2 | Weekly, 10 days away | on schedule | PASS: healthy | |
| R3 | Weekly, 2 weeks away | late | PASS: drifting | |
| R4 | Weekly, a month away | at risk | PASS: at risk | |
| R5 | Monthly, 20 days away | on schedule | PASS: healthy | late after 45d, at risk after 75d |
| R6 | Monthly, 50 days away | late | PASS: drifting | |
| R7 | Monthly, 3 months away | at risk | PASS: at risk | |
| R8 | Every 3 months, 100 days away | on schedule | PASS: healthy | late after 135d, at risk after 225d |
| R9 | Every 3 months, 200 days away | late | PASS: drifting | |
| R10 | Daily coffee, 3 days away | late | healthy, which is fine (late after 4d); my expectation was too strict | late after 4d, at risk after 11d |
| R11 | Daily coffee, 2 weeks away | at risk | PASS: at risk | |
| R12 | Irregular (gaps of 3 to 60 days), 10 days away | on schedule | PASS: healthy (gets extra slack) | late after 18.9d |
| R13 | Irregular, 5 months away | at risk | PASS: at risk | |
| R14 | Weekly with one 4-month break last year, 10 days away | on schedule | PASS: break ignored, still weekly | |
| R15 | Summer-only (weekly Jun–Aug, 2 years), now November | seasonal, don't chase | **ISSUE:** spotted as seasonal, but status is at risk and the sending engine ignores the seasonal flag, so they'd get win-backs in the off-season | |
| R16 | Was weekly, slowed to every 3 weeks, 25 days away | slightly late | **ISSUE:** at risk; the old weekly habit still sets the rhythm | judged as every 7d |
| R17 | Was monthly, now weekly, 20 days away | late (new habit broken) | **ISSUE:** healthy; the old monthly habit hides the early warning | judged as every 27d |
| R18 | 5 visits in one week, a year ago | at risk | PASS | |
| R19 | Only 2 visits | low confidence | PASS: low, healthy | |
| R20 | 1 visit, 60 days ago | no rhythm, not chased by default | PASS: confidence insufficient (skipped unless the owner opts in) | |
| R21 | Bad future-dated visit | ignored | PASS | |
| R22 | POS gave totals only (10 visits over 300 days) | on schedule | PASS: averages about 31d, healthy, low confidence | |
| R23 | Weekly regular gone a month, then came back yesterday | at risk, then recovered | PASS: at risk, then recovered | |

**Root causes (engine changes, so wait until Shopify approves):**
1. **Changing habits (R16, R17):** the rhythm is the median of ALL past gaps. Weigh the most recent gaps more (for example, the median of the last 6 gaps when it differs a lot from the long-term one).
2. **Seasonal customers (R15):** `seasonal_hint` is computed but only shown as a badge. Win-back should hold until shortly before their usual season, or send one "see you next season" note instead of the win-back steps.

# Round 3 (2026-11-29): engine rules, quiet hours, card math, more database checks

**95 checks: 91 pass, 4 findings (2 new small bugs, 1 known, 1 display).** Nothing was sent or saved.

## Campaign wording → who it reaches (live engine code, run offline): 23 of 24 pass
- **Welcome** reaches brand-new customers only. It skips 2-year regulars, and skips customers whose only visit was imported from before the campaign existed.
- **Second-visit nudge** stops once they come back.
- **Anniversary** fires at 13 months but not at 6.
- **Milestones:** visit 5 fires and visit 4 doesn't; "10 classes" works.
- **Money rules:**
  - "Spent $500+" works.
  - "Big order $200+" fires for a fresh $250 order but not for one 20 days old.
  - VIP works.
- **Owner day-count override:** "90-day inactive" fires at 95 days, not at 60.
- **"At risk" wording** skips customers who are only drifting.
- **One-visit customers** are only chased if the owner opts in.
- **Unknown wording** ("Birthday treat") and "Members: …" do nothing; there's no guessing.
- **Known latent bug:** "First visit" wording also reaches a 40-visit regular (already on the after-Shopify list).

## Quiet hours (business in NY): 20 of 20 pass
- **NY customers:** Mon 8:59am closed, 9:00 open; Sat 7:59pm open, 8:00pm closed; Sun 11:30am closed, 12:00 open.
- **California:** closed at 9am NY (6am there), open at 9am Pacific.
- **Hawaii:** open at 2pm NY, closed at 1pm NY.
- **Florida** (split time zone) waits for the panhandle.
- **Phone with no address:** a 212 number is open at 9:30am NY; a 310 number is closed at 10am NY. A toll-free number gets the all-US window.
- **Typed states:** "N.Y." and "ca" are understood. A ZIP of 90210 maps to Pacific.
- **Special days and places:** the daylight-saving day, Arizona in summer and Puerto Rico all work.
- The engine's own self-check passes.

## Phone numbers: 8 of 8 pass
- Every common US format is accepted.
- UK numbers, 7-digit numbers, a 011 area code and numbers with an extension are refused, never texted.

## Names and sender: 5 of 6 pass
- Normal names, no name ("Hi there"), no business name ("us"), header-injection in the sender name, and HTML in names are all handled.
- **NEW BUG:** a name that is only spaces gives "Hi ," instead of "Hi there,". 0 customers have this today.

## Plan card + members card math: 13 of 13 pass (no NaN, negative or "undefined")
- **Café, $6 tickets:** no discount offered, profit about $17 after $24 of postcards (thin but honest).
- **Auto shop, $400 tickets:** $40 off orders of $300+.
- **Very large business:** 12,000 customers formatted correctly.
- **Numbers arriving as text** from the database are handled.
- **Online stores** say "orders".
- **Display notes:**
  - Only newer customers slipping shows "+$0 extra profit".
  - A gym with every member active still shows the card with "+0 kept" and a Start button. It would be better hidden or replaced by "All your members are active".

## Database, round 3: 16 of 18 pass
| # | Scenario | Result |
|---|---|---|
| U1 | Person unsubscribes from business A (email typed in mixed case) | PASS: blocked at A |
| U2 | Same person at business B | PASS: still reachable at B |
| U3 | Clicks unsubscribe twice | PASS: one block, no error |
| W1 | 3 win-back messages since last visit | PASS: counted 3 (limit reached) |
| W2 | They come back | PASS: count starts over |
| W3 | A failed send | PASS: not counted |
| O1 | Engine retries issuing a code | PASS: same code, not two |
| O2 | Owner redeems the code | PASS: redeemed |
| O3 | Same code used twice | PASS: refused (already used) |
| O4 | Another business tries the code | PASS: refused (not for this business) |
| O5 | Made-up code on the public page | PASS: returns nothing (my test marked it fail; reviewed, it's correct) |
| S1 | Search box gets `%' or 1=1 --` | PASS: treated as text |
| S2 | Search box gets 20,000 characters | PASS: no crash |
| S3 | Page size of 1,000,000 asked for | PASS: capped at 500 |
| S4 | Business B searches for A's customers | PASS: none returned |
| L1 | 5 tries against a limit of 3 | PASS: 3 allowed |
| V1 | POS sends a -$50 refund order | PASS: not counted as money spent |
| D1 | Owner deletes a customer | **NEW BUG:** visits, rhythm and sends are gone, but their one-time offer code stays and can still be redeemed (`offer_codes` has no link to customers). No personal data is in the code row. |
