-- STAGED (do not apply before Shopify approval). Photo postcards: the website photo chosen for the card front.
alter table public.campaigns add column if not exists postcard_photo_url text;
-- only https photo addresses, capped length
alter table public.campaigns drop constraint if exists campaigns_postcard_photo_url_check;
alter table public.campaigns add constraint campaigns_postcard_photo_url_check
  check (postcard_photo_url is null or (postcard_photo_url ~ '^https://' and length(postcard_photo_url) <= 1500));
