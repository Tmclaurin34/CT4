#!/usr/bin/env python3
"""Sign-up agreement + Terms cover the automatic mailer's use of website / Instagram content (PREVIEW ONLY).

- index.html: the sign-up agreement box (legalConsent, used by both sign-up forms) now also says Clicktide
  may use the logo, photos and details from the business's website or connected Instagram to design its
  mail, that the owner has the rights to them, and that nothing prints or mails without approval.
- terms.html: adds that authorization to "7. Connected platforms" and the matching license to
  "11. Intellectual property" (no renumbering).
Idempotent (MARK). Usage: python3 site-patches/photo_consent_patch.py <site_dir>
"""
import os
import sys

MARK = "ct-photo-consent"
d = sys.argv[1]

def patch(name, pairs):
    p = os.path.join(d, name)
    s = open(p, encoding="utf-8").read()
    if MARK in s:
        print(name, "already patched"); return
    for old, new in pairs:
        n = s.count(old)
        if n != 1:
            sys.exit(f"{name}: anchor found {n} times: {old[:70]}")
        s = s.replace(old, new)
    open(p, "w", encoding="utf-8").write(s)
    print(name, "patched")

patch("index.html", [(
    "and authorize Clicktide to provide customer messaging, platform connection, retention campaign, and gift fulfillment services on behalf of my business.</span>",
    "and authorize Clicktide to provide customer messaging, platform connection, retention campaign, and gift fulfillment services on behalf of my business."
    " I also allow Clicktide to use the logo, photos and business details from my website or connected Instagram to design my mail, and I confirm I own or have the right to use them."
    " Nothing is printed or mailed until I approve it.<!-- " + MARK + " --></span>",
)])

patch("terms.html", [
    ("Your use of connected platforms remains subject to their own terms.</p>",
     "Your use of connected platforms remains subject to their own terms.</p>\n"
     "  <p><!-- " + MARK + " -->If you add your business website or connect Instagram, you authorize Clicktide to read that public website, and the Instagram business account you choose to connect,"
     " and to copy your logo, photos, and business details (such as hours, address, phone number, and the services you list) to design your mailers and postcards."
     " Clicktide only asks Instagram for permission to read your profile and posts. It cannot post, comment, or read messages, and it does not keep the Instagram access key after copying your photos."
     " You can disconnect Instagram or remove your website at any time, and Clicktide then deletes the copied photos.</p>"),
    ("You grant Clicktide the limited rights needed to host, process, display, transmit, and use that material to provide and improve the service.</p>",
     "You grant Clicktide the limited rights needed to host, process, display, transmit, and use that material to provide and improve the service.</p>\n"
     "  <p>You confirm that you own, or have permission to use, the logos, photos, and other content on the website or Instagram account you connect, and that printing them in mail to your customers"
     " does not infringe anyone else's rights. Photos of people must be ones you are allowed to use for marketing. Clicktide skips stock photos and close-up faces automatically,"
     " but you remain responsible for the content you approve. Nothing is printed or mailed until you approve the design.</p>"),
])
