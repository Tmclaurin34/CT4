#!/usr/bin/env python3
"""campaign-runner: member-aware sends for subscription businesses (STAGED until after the Shopify review).

Pairs with migration 20261129020000_member_subscriptions.sql (LIVE), member-sync (LIVE) and the
preview "Your members" card (site-patches/member_card_patch.py), whose Start installs:
  "Members: paying but not coming in"  -> member_status not_coming (check-ins only)
  "Members: cancelled"                 -> member_status cancelled / cancelling
Until this ships, the live engine treats those triggers as unsupported and sends nothing.

- Member statuses are read once per business (clicktide_member_status) and ONLY when that business
  has a "Members:" campaign, so every other business runs exactly as before.
- Members are then left out of the generic visit-based win-back (a monthly charge is not a visit),
  so nobody gets both.
- No card / payment messages: a failed card is between the business and its member (owner:
  "take the card feature out, that's just internal"); those people simply count as members.
- Not counted as win-back touches; each campaign's own cooldown applies (14 / 30 / 365 days).
Anchored + idempotent. Usage: python3 member_runner_patch.py <campaign-runner/index.ts>
"""
import sys

MARK = "// ct-members-runner"
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)

def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"anchor found {n} times: {old[:90]}")
    s = s.replace(old, new)

# 1) type
rep("type Rhythm = {",
    MARK + "\n// Subscription member verdict (clicktide_member_status).\n"
    "type Member = { member_status: string };\n"
    "const isMemberTrigger = (t: string) => /^members?:/i.test(String(t || \"\").trim());\n"
    "type Rhythm = {")

# 2) matcher: member triggers first (before anniversary's "member for" and everything else)
rep("function matchesTrigger(trigger: string, c: Customer, churnDays: number, campCreatedAt?: string, rh?: Rhythm, includeEstimated = false) {",
    "function matchesTrigger(trigger: string, c: Customer, churnDays: number, campCreatedAt?: string, rh?: Rhythm, includeEstimated = false, mem?: Member) {\n"
    "  if (isMemberTrigger(trigger)) {\n"
    "    const tt = String(trigger).toLowerCase();\n"
    "    const st = mem?.member_status || \"\";\n"
    "    if (/not coming|paying but|lapsing/.test(tt)) return { match: st === \"not_coming\", reason: \"member\" };\n"
    "    if (/cancel/.test(tt)) return { match: st === \"cancelled\" || st === \"cancelling\", reason: \"member\" };\n"
    "    return { match: false, reason: \"unsupported\" };\n"
    "  }")

# 4) load member statuses per business (only when it has a Members: campaign)
rep("        let emailTpl: EmailTemplate | null = null;",
    "        const members = new Map<number, Member>();\n"
    "        if (userCampaigns.some((k) => isMemberTrigger(k.trigger || \"\"))) {\n"
    "          try {\n"
    "            const rows = await rest(\"/rest/v1/rpc/clicktide_member_status\", { method: \"POST\", body: JSON.stringify({ p_user: userId }) }) as Array<Member & { customer_id: number }>;\n"
    "            for (const r of rows || []) members.set(Number(r.customer_id), r);\n"
    "          } catch (e) {\n"
    "            members.clear(); // no member data: member campaigns match nobody this hour\n"
    "            globalThis.console?.error(\"member statuses unavailable\", e);\n"
    "          }\n"
    "        }\n\n"
    "        let emailTpl: EmailTemplate | null = null;")

# 5) pass the verdict in; keep members out of the generic win-back
rep("            const { match, reason } = matchesTrigger(campaign.trigger || \"\", customer, churnDays, campaign.created_at, rh, !!biz?.winback_include_estimated);",
    "            const mem = members.get(Number(customer.id));\n"
    "            const { match, reason } = matchesTrigger(campaign.trigger || \"\", customer, churnDays, campaign.created_at, rh, !!biz?.winback_include_estimated, mem);")
rep("            if (posStale && (reason === \"inactive\" || reason === \"second_visit\")) {",
    "            // A subscription member is followed by their membership, not by payment \"visits\".\n"
    "            if (reason === \"inactive\" && mem) {\n"
    "              summary.skipped.no_match++;\n"
    "              continue;\n"
    "            }\n"
    "            if (posStale && (reason === \"inactive\" || reason === \"second_visit\")) {")

open(p, "w", encoding="utf-8").write(s)
print("patched")
