# Meta App Review pack: Connect Instagram (Clicktide app 1457046206603067)

Status 2026-11-29: Connect Instagram works end to end in testing (@goclicktide on the Test Business). Other businesses can't connect until Meta approves **Advanced Access** for `instagram_basic`.

## Already done
- App settings → Basic: privacy policy `https://goclicktide.com/privacy`, terms `https://goclicktide.com/terms`, app domain `goclicktide.com`, category "Business and pages", contact email clicktidebusiness@gmail.com, data deletion callback set. Saved.
- Facebook Login for Business: config "Clicktide - read photos" (id 1174611168593934), `instagram_basic` only, no ad accounts. Redirect, deauthorize and data-deletion URLs point at the `instagram-connect` function.
- App icon file made: `clicktide-app-icon-1024.png` (1024×1024, from favicon.svg).
- Disconnect deletes the connection, the photo list and the Cloudinary copies. Meta's deauthorize and data-deletion callbacks are signature-checked.

## Owner steps, in order
1. **App icon.** Meta → App settings → Basic → drag `outputs/meta-app-review/clicktide-app-icon-1024.png` onto "App icon", crop to the full square, then **Save changes**.
2. **Privacy policy Instagram section.** Meta's reviewers read it. `privacy-instagram-section.html` goes into privacy.html after the "Shopify stores" part. This changes a LIVE page, so it needs the owner's OK (Shopify review freeze). It's text only, and it describes a feature that's on preview. Recommend: publish it just before submitting to Meta.
3. ✅ **SUBMITTED 2026-11-29**, in review for about 2 business days. It went in with the Articles of Organization, and the connection was proven by verifying the domain (Cloudflare TXT record). Original instructions: **Business verification** of the **Clicktide** portfolio (id 1887151649103059): Meta Business Suite → Security Center → Start verification. You need the legal business name, address and phone, plus one document showing the name and address: EIN letter (IRS CP 575 / 147C), business license, articles of organization, or a utility bill. Meta's answer usually takes 1–5 business days. Only the owner can upload documents.
4. **Become a Tech Provider.** Dashboard → "Become a Tech Provider" → "Yes, I'm a Tech Provider". Meta says this **can't be undone**. It's the right choice: Clicktide reads data for other businesses. The owner clicks it.
5. **Post 4–6 real photos on @goclicktide** before recording, so the reviewer sees photos land on the mailer. Use photos of the product, or mailers and postcards Clicktide has made.
6. **Record the screencast** (script below) and submit (texts below).

## Permission text: `instagram_basic`
> Clicktide is a customer win-back service for small local businesses (cafés, salons, gyms, shops). Clicktide designs printed welcome-back mailers and postcards that the business sends to regular customers who have stopped visiting. When a business owner taps "Connect Instagram" in their Clicktide dashboard, we use instagram_basic once to read their own Instagram business account's profile picture and recent photo posts. We copy up to 12 photos so the owner's mailer and postcard show their real products and work instead of stock images. We check each photo automatically and skip graphics, text posts and close-up faces. The owner sees the finished design and must approve it before anything is printed or mailed. We never post, comment, read messages, or access followers, and we don't keep the access token after the photos are copied. The owner can disconnect at any time, and that deletes the copies.

## Reviewer test instructions
1. Go to https://goclicktide.com and click **Log in**. Email: `<test account email>`, password: `<test password>`. Put fresh test credentials here at submit time. Never put a real owner's password here.
2. On **Overview**, find the card **"Your welcome-back mailer"** and click **Connect Instagram**.
3. Log in with your Instagram/Facebook test account. Choose the business portfolio and Instagram account and click **Confirm**.
4. You're returned to the Clicktide dashboard with "Instagram connected". The mailer card now says **"Made from instagram.com/<account>"** and uses that account's photos and profile picture.
5. Optional: click **Disconnect Instagram** to see the data deleted.

**Note:** Connect Instagram is only on the preview dashboard today. The live site gets it after Shopify approves. Before submitting, either ship it live or give reviewers the preview URL. Meta prefers the production URL.

## Screencast script (about 90 seconds, English, show the real UI)
1. 0:00 Clicktide homepage → **Log in** → dashboard Overview.
2. 0:10 Point at "Your welcome-back mailer" (no photos yet) → click **Connect Instagram**.
3. 0:20 Meta's login: show the Clicktide name, then choose portfolio + Instagram account. **Pause on the review screen that says "Access profile and posts".**
4. 0:40 Click **Confirm** → back in Clicktide → toast "Instagram connected".
5. 0:50 Scroll the mailer: Instagram photos on the panels, profile picture as the logo, "Made from instagram.com/…".
6. 1:05 Show the **Looks good, use my photos** approval line: nothing mails without approval.
7. 1:15 Click **Disconnect Instagram** → confirm → photos gone.

## Open questions
- Production vs preview for review (see the note above).
- The goclicktide portfolio (1726207478514012) was auto-made by Meta when signing in with Instagram. It's harmless. Keep it as the home of @goclicktide.
