#!/usr/bin/env python3
"""Win-back timed by EACH CUSTOMER'S OWN rhythm by default (PREVIEW, 2026-11-29).
Needs the sp* plan quiz and plan_ready_real_patch.py.

Owner: "we don't know how long a customer being away is for that business." A fixed "60 days"
guessed from the business type is wrong for most regulars. The engine (campaign-runner, live v63)
already decides per customer when a win-back trigger has NO number: "win-back ... drift" fires
when the rhythm engine says that customer is drifting, "win-back ... at risk" when they're well
past it (customer_rhythm). Campaigns run in id order with 7 days between win-back touches, so the
plan installs message -> postcard -> gift and they arrive in that order.

- New first answer to "how often do they come?": "Let Clicktide learn each customer's rhythm
  (recommended)" = freq "auto", now the default (the old fixed choices stay available).
- auto -> triggers "Win-back: drifting from their usual rhythm" / "Win-back: at risk, well past
  their usual rhythm" / "Win-back: at risk, still away after the postcard"; wording everywhere
  (quiz summary, building steps, results, timeline, the plan-ready card) explains it.
Idempotent (MARK). Usage: python3 site-patches/plan_rhythm_patch.py <index.html>
"""
import sys

MARK = "/*ct-plan-rhythm*/"
path = sys.argv[1]
s = open(path, encoding="utf-8").read()
if MARK in s:
    print("already patched"); sys.exit(0)
if "/*ct-plan-real*/" not in s:
    sys.exit("run plan_ready_real_patch.py first")

def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"anchor found {n} times: {old[:90]}")
    s = s.replace(old, new)

T1 = "Win-back: drifting from their usual rhythm"
T2 = "Win-back: at risk, well past their usual rhythm"
T3 = "Win-back: at risk, still away after the postcard"

# 1) the new default answer
rep('var SPQ_FQ=[["weekly","Every week"]',
    'var SPQ_FQ=[["auto","Let Clicktide learn each customer\'s rhythm (recommended)"],["weekly","Every week"]')
rep("function spqDefaultFreq(){",
    MARK + 'function spqDefaultFreq(){return "auto";}\nfunction spqAuto(){return !SPQ.freq||SPQ.freq==="auto";}\nfunction spqGuessFreq(){')
rep('function spqDays(){return SPQ_FREQ[SPQ.freq]||SPQ_FREQ.weeks;}',
    'function spqDays(){return SPQ_FREQ[spqAuto()?spqGuessFreq():SPQ.freq]||SPQ_FREQ.weeks;}')

# 2) the campaigns the plan installs
rep('name:"Playbook: Day-"+d[0]+" friendly message",trigger:d[0]+"-day inactive"',
    'name:spqAuto()?"Playbook: Rhythm friendly message":"Playbook: Day-"+d[0]+" friendly message",trigger:spqAuto()?"' + T1 + '":d[0]+"-day inactive"')
rep('name:"Playbook: Day-"+d[1]+" postcard",trigger:d[1]+"-day inactive"',
    'name:spqAuto()?"Playbook: Rhythm postcard":"Playbook: Day-"+d[1]+" postcard",trigger:spqAuto()?"' + T2 + '":d[1]+"-day inactive"')
rep('name:"Playbook: Day-"+d[1]+" second message",trigger:d[1]+"-day inactive"',
    'name:spqAuto()?"Playbook: Rhythm second message":"Playbook: Day-"+d[1]+" second message",trigger:spqAuto()?"' + T2 + '":d[1]+"-day inactive"')
rep('name:"Playbook: Day-"+d[2]+" thank-you gift",trigger:d[2]+"-day inactive"',
    'name:spqAuto()?"Playbook: Rhythm thank-you gift":"Playbook: Day-"+d[2]+" thank-you gift",trigger:spqAuto()?"' + T3 + '":d[2]+"-day inactive"')

# 3) wording
rep('function spqWhen(t){\n  var web=spqKind()==="web",m;',
    'function spqWhen(t){\n  var web=spqKind()==="web",m;\n'
    '  if(/^Win-back: drifting/.test(t))return "When they\'re late, by their own rhythm";\n'
    '  if(/^Win-back: at risk, well past/.test(t))return "When they\'re well past their own rhythm";\n'
    '  if(/^Win-back: at risk, still away/.test(t))return "A week later, if they\'re still away";')
rep('if(spqHas("goals","winback"))out.push("Win-back: day "+d[0]+" message"',
    'if(spqHas("goals","winback")&&spqAuto())out.push("Win-back: a message when someone is late by their own rhythm"+(off?" with your offer":"")+", then a "+(post?"postcard":"second message")+(gift?", then a small gift":""));\n'
    '  else if(spqHas("goals","winback"))out.push("Win-back: day "+d[0]+" message"')
rep('if(spqHas("goals","winback"))out.push("Matching your "+W.who+"\' rhythm ("+spqLabel(SPQ_FQ,SPQ.freq).toLowerCase()+") → first check-in at day "+d[0]);',
    'if(spqHas("goals","winback"))out.push(spqAuto()?"Learning each of your "+W.who+"\' own rhythm → they hear from you only when they\'re late for them":"Matching your "+W.who+"\' rhythm ("+spqLabel(SPQ_FQ,SPQ.freq).toLowerCase()+") → first check-in at day "+d[0]);')
rep('var sub=spqBizLabel();if(spqHas("goals","winback"))sub+=',
    'var sub=spqBizLabel();if(spqHas("goals","winback")&&spqAuto())sub+=" · timed to each customer\'s own rhythm";else if(spqHas("goals","winback"))sub+=')
rep("h+=card(\"When Clicktide steps in\",'<div style=\"font-size:13.5px;color:#3B3F46;line-height:1.6\">Your '",
    "h+=card(\"When Clicktide steps in\",spqAuto()?'<div style=\"font-size:13.5px;color:#3B3F46;line-height:1.6\">Clicktide learns <b style=\"color:#0F1115\">each customer\\'s own rhythm</b> from their visits. Someone who usually comes every 2 weeks hears from you after about 3 weeks away; someone who comes every 2 months, after about 3 months. Regulars who are on schedule never get a \"we miss you.\"</div>':'<div style=\"font-size:13.5px;color:#3B3F46;line-height:1.6\">Your '")

# 4) the plan-ready card
rep('row("After "+dd[0]+" days away","A friendly email"',
    'row("Late, by their own rhythm","A friendly email"')
rep('row("After "+dd[1]+" days away","A postcard in your brand colors")',
    'row("Well past their rhythm","A postcard in your brand colors")')
rep('row("After "+dd[2]+" days away","A branded gift, only if you approve it")',
    'row("A week later, still away","A branded gift, only if you approve it")')
rep("+'<div style=\"font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#8A9099;margin-bottom:4px\">What Clicktide will do</div>'",
    "+'<div style=\"font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#8A9099;margin-bottom:4px\">What Clicktide will do</div>'"
    "+'<div style=\"font-size:12.5px;color:#646A73;margin:-2px 0 6px\">Timed to each customer: someone who comes every 2 weeks is late after about 3; a once-a-quarter customer, after about 4 months.</div>'")

open(path, "w", encoding="utf-8").write(s)
print("patched")
