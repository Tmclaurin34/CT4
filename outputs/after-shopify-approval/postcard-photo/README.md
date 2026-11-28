# Photo postcards (website photo on the regular 4×6 card): ship after Shopify approval

**Preview (done):** `site-patches/postcard_photo_patch.py` adds a "Photo" card design to the campaign builder. It shows the best website photo full-bleed, with the logo and business name. It's chosen automatically for new postcard campaigns when the business has an approved website photo. Preview: https://345786f0.clicktide-app.pages.dev (branch droplist-dashboard).

**Why the live system is safe today:** saving `postcard_design = "photo"` is harmless. The live campaign-runner prints any design name it doesn't know as "bold" (Modern), and `campaigns.postcard_design` has no constraint.

## Steps to ship
1. Apply `01_migration_postcard_photo_url.sql` (adds `campaigns.postcard_photo_url`, https only).
2. Front end: in the campaign insert/update, also save `postcard_photo_url: ty==="postcard"&&cmPcDesign==="photo"?ctamPostcardPhoto():null`. This is NOT in the preview, because the column doesn't exist yet. Better: copy the photo into our storage or Cloudinary first, so the card doesn't depend on the website.
3. Runner: download the live campaign-runner, run `02_runner_postcard_photo.py` on it, diff, deploy, re-download and cmp. Confirm with one Lob test-key postcard whose thumbnail shows the photo.
4. **Print quality:** a 4×6 front with bleed needs about 1875×1275 px. Many website photos are smaller, for example MT Nail Bar's 1400×1400 crops to about 1400×950, which comes out soft. Turn on Cloudinary (`CLOUDINARY_URL`) so `photo-enhance` sharpens it automatically, or show a "might print soft" note.
