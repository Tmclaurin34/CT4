# Businesses with more than one location: plan (after the Shopify review)

Written 2026-11-29. **Nothing is built yet.**

## How it works today
- **Square:** all of a business's locations (up to 10, `platform-sync` `locIds.slice(0,10)`) feed **one customer list**.
  - Right: a regular who visits two locations is one customer, and isn't "lost" when they switch.
- **Clover and others with one account per location:** the database allows several connections per business (unique on user + platform + merchant). The dashboard isn't built around it and it hasn't been tested.
- **What's missing:**
  - The location of a sale isn't saved: the order mapping drops `location_id`, and `customer_visits` has no location column.
  - Mail, texts and the check-in QR code use one address.
  - There's no per-location reporting.

## Step 1 (small)
1. **Keep one account per brand,** all locations in one customer list.
2. **Save the location with every sale.**
   - Square: `order.location_id`.
   - Shopify POS: the order's retail location.
   - Clover: one connection = one location.
   - Stripe and online orders: no location (see rule 3 below).
3. **Choose each customer's home location** (shown on the Customers page; the owner can change it), in this order:
   1. **Where they buy most**, with recent visits counting more. If their habits change, the home location follows on its own.
   2. **A check-in at a location's own QR code** counts as a visit there.
   3. **No location on their sales** (old imports, Stripe, online orders): the location nearest their mailing address or ZIP.
   4. **Nothing to go on:** the mail lists every location ("Find us in Glen Cove · Huntington · Oyster Bay"), never a guess.
4. **Mail and texts use the home location's** address, phone, hours and photos.
   - The mailer gets a per-location block.
   - The website reader can read each location's page.
5. **Owner rule: never send a customer to a location in another area.**
   - A customer who has been to a location only ever hears about **the locations they actually use.** Their mail never shows a store they haven't visited just because it's closer to their address or newer.
   - "Nearest to their address" (rule 3) is used **only** when there's no location on any of their sales or check-ins.
   - The "list every location" fallback is **only** for customers with no location history and no usable address.
   - Test before shipping: a Glen Cove-only customer must get Glen Cove mail, never Huntington or Oyster Bay, even if their address is closer to another store.
6. **Safety:**
   - Offers work at **every** location, so a wrong guess costs the customer nothing.
   - Win-back timing uses **all locations together**, so switching stores isn't drifting.
7. **One QR check-in code per location.**
8. **A location filter** on the Overview and Customers pages.

## Step 2 (only if bigger chains sign up)
- Separate logins for each location's manager.
- Separate reports per location.
- More than 10 Square locations.

## Test before shipping
- **Square sandbox:** add a second test location, put sales at both, and check home-location picks, that a one-location customer is never mailed about the other location, a customer switching locations, and refund and payment-only sales (gaps #16 and #17 in SCENARIO-GAPS.md).
- **Rhythm suite** (`outputs/scenario-tests/rhythm_sim.py`): add customers who switch stores. They must not be flagged as drifting.
