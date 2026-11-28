# Automatic welcome-back mailer (website at signup, shown on the dashboard)

Status 2026-11-28: **PREVIEW ONLY** (droplist preview dashboard). The live signup and dashboard are untouched.

The owner asked for no separate studio ("just take the website on signup and show it on their dashboard") and for everything to be automatic ("less work for customers"). The standalone Mailer Studio page was retired: its CF branch `mailer-studio` now serves a "moved" notice, and its folder was deleted.

## What the owner sees
1. **Signup:** one optional "Business Website" box, saved to `clicktide.website`. Existing accounts can add it from Profile, or from the card itself.
2. **Overview card, "Your welcome-back mailer":** built automatically from the website.
   - Template by the owner's business type: gym, cafe/bakery, restaurant/bar, salon/barber/spa, retail, auto.
   - Logo: the owner's uploaded logo first, then the one found on the site.
   - Main color: the owner's chosen brand color first, then the site's color.
   - Hours, address and phone; the best photos by Claude's cover score, skipping stock photos and close-up faces.
   - Photos too small for print are sharpened automatically by `photo-enhance` once Cloudinary is on.
3. **One tap:** "Looks good, use my photos". The tap confirms the owner has the rights. Optional: "Use a different cover photo". There's no editor.
4. **No website:** one box, "Design my mailer".

## Pieces
- **`site-patches/auto_mailer_patch.py`** (MARK `/* ct-auto-mailer */`). Applied to `outputs/droplist-site/index.html`; preview at https://eb7f0288.clicktide-app.pages.dev (branch `droplist-dashboard`). Backup before the patch: `scratchpad/droplist_index.before-automailer.html`. The helpers sit before `function shippingAddressComplete(a){`, outside the security script's idx-mfa-block. `apply_frontend_fixes.py --check` = 0 and all inline scripts pass `node --check`.
- **Edge fns `site-brand-scan` and `photo-enhance`**, deployed with every security-review fix in place:
  - query string stripped before fetching;
  - DNS cache expires after 45 s, holding at most 200 hosts;
  - the house `clientIp()` helper;
  - IP actor is an HMAC keyed with the service-role key;
  - scan and enhance counted separately (`kind`);
  - `photo-enhance` only accepts `{url_key, photo}` from a stored scan and makes its copy eagerly, so Strict transformations can stay ON;
  - Claude output whitelisted and coerced;
  - constant-time cron key;
  - 75 s scan deadline.
- **Migrations** (both applied): `20261128210000_site_brand_scan` and `20261128220000_site_scan_kind_purge` (the `kind` column plus nightly cron `clicktide-site-scan-purge` at 04:35).

## To ship (after Shopify approves)
1. **Cloudinary:** the owner sets the Supabase secret `CLOUDINARY_URL`, and in Cloudinary turns on **Settings → Security → Strict transformations** (the security review asked for this). Then test that a small photo comes back sharpened, and that `photo:"logo"` comes back as an SVG.
2. **Apply the patch to live `index.html`.** Download it from clicktide-app.pages.dev, apply, run `--check` = 0 and `node --check`, tell the security session, race-check, deploy main, and sync `clicktide-cloudflare-live`.
3. **Save the approval and the scan server-side**, not in localStorage. Add a `mailer_designs` table with owner RLS plus the aal2 restrictive policy, storing `rights_confirmed_at`. Copy the chosen photos into our storage.
4. **Real per-customer data and Lob self-mailer sending:** see the earlier plan (save each customer's top items during POS sync, update the Shopify data-protection form first, set Lob self-mailer pricing and add a price rule).
5. **Instagram/Facebook photos:** these need a Meta app and app review. Without that, social links get a friendly "add your website instead" message.

## Update: catalog look (2026-11-28)
The owner asked for it to look like the Victoria's Secret mailer. `site-patches/auto_mailer_catalog_patch.py` (MARK `/* ct-auto-mailer-catalog */`; run it after auto_mailer_patch.py) switches the card to a catalog design:
- Outside: full-bleed photos on every panel, uppercase Playfair Display serif headlines ("'Tis the season to shine" in Nov–Dec), and a "NEW: <first service>" address panel tinted in the brand color.
- Inside: a full-bleed photo with "your usual" caption, a 2×2 photo spread ("Treat yourself") listing services, and a dark stacked coupon strip with a date and the business name on every offer.
- Also new: `site-brand-scan` now probes 40 images (was 24), keeps 16 photos, and extracts `services[{name, price}]` (price only when the site states it).
- "Stock" now blocks only on hard evidence (file name / stock host). Claude's "looks stock" opinion only ranks a photo lower (`maybe_stock`).
- Nail salons get their own wording when the name or site contains "nail".
- Preview: https://05d44d63.clicktide-app.pages.dev (branch droplist-dashboard). Backup before this patch: scratchpad/droplist_index.before-catalog.html.

## Update: JavaScript galleries (2026-11-28)
`site-brand-scan` can read pages through **Cloudflare Browser Rendering** (REST `/accounts/{id}/browser-rendering/content`, networkidle2). It does this only when the plain HTML gave fewer than 25 images, and renders at most the home page plus one gallery/training/about page. Rendering happens in Cloudflare's browser, and the URL goes through the same public-site check first. The scan deadline is now 90 s.
**Off until the owner adds the Supabase secret `CF_BROWSER_TOKEN`:** a Cloudflare API token with Account → Browser Rendering → Edit. `CF_ACCOUNT_ID` defaults to the clicktide account. The existing Pages token can't do this (returned an authentication error). Test on glencovefitness.com: its clean pro photos are in a commoninja slider that only loads with JavaScript. `found.rendered` in the scan result shows how many pages were rendered.
Also: photos with baked-in overlays (has_overlay) are excluded; no photo repeats (extra panels use brand color with serif stats/list); the cover headline is "It's the season to shine".
