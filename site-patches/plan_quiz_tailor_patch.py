#!/usr/bin/env python3
"""Plan quiz tailored to the business type (2026-11-28, from a reviewer's note).
- In-person businesses (fitness, beauty, food, services) are never asked "in store or online?":
  their offers are redeemed in the shop. E-commerce and tech are web-only. Only shops that can
  sell both ways (local retail, boutique, gift shop, pet store, other, or a store on Shopify) are asked.
- Wording follows the business: members / clients / regulars / customers, "come in" vs "book" vs "reorder".
- Offers read "on your next order" for online businesses, "on your next visit" otherwise.
- Big-order ($500+) thank-you is hidden for food & drink. Free-item examples match the business."""
import sys, pathlib
p = pathlib.Path(sys.argv[1]); s = p.read_text(encoding="utf-8")
if "function spqKind" in s: print("already applied"); sys.exit(0)
def rep(a, b):
    global s
    assert s.count(a) == 1, "anchor: " + a[:60]
    s = s.replace(a, b)
rep('function spqHas(k,v){', r'''function spqBizId(){try{return (typeof obB!=="undefined"&&obB)||(typeof bizLock!=="undefined"&&bizLock&&bizLock.business_type)||"";}catch(e){return "";}}
function spqCat(){try{var id=spqBizId();for(var i=0;i<CATS.length;i++){if(CATS[i].biz.some(function(b){return b.id===id;}))return CATS[i].id;}}catch(e){}return "other";}
// instore = customers redeem in person; web = online only; mixed = could be either (ask).
function spqKind(){
  var id=spqBizId(),c=spqCat(),pl=(typeof obP!=="undefined"&&obP)||"";
  if(id==="ecom")return "web";
  if(c==="tech")return "web";
  if(c==="fitness"||c==="beauty"||c==="food"||c==="services")return "instore";
  if(pl==="shopify"&&(id==="localretail"||id==="boutique"||id==="giftshop"||id==="petstore"))return "mixed";
  return "mixed";
}
function spqWords(){
  var c=spqCat(),k=spqKind();
  if(c==="fitness")return {who:"members",often:"How often do your members usually come in?",item:"e.g. guest pass, smoothie, free class"};
  if(c==="beauty")return {who:"clients",often:"How often do your clients usually book?",item:"e.g. brow wax, deep-conditioning treatment, nail art"};
  if(c==="food")return {who:"regulars",often:"How often do your regulars usually come in?",item:"e.g. coffee, pastry, appetizer"};
  if(c==="services")return {who:"clients",often:"How often do your clients usually book you?",item:"e.g. free add-on service, nail trim, tire rotation"};
  if(c==="tech")return {who:"clients",often:"How often do your clients usually buy or renew?",item:"e.g. free month, setup session, extra seat"};
  if(k==="web")return {who:"customers",often:"How often do your customers usually reorder?",item:"e.g. free shipping, sample, gift with order"};
  return {who:"customers",often:"How often do your regulars usually shop with you?",item:"e.g. tote bag, gift wrap, free treat"};
}
function spqHas(k,v){''')
rep('''  var q=[{k:"goals",multi:true,t:"What do you want Clicktide to do for you?",sub:"Pick all that apply.",o:SPQ_GOALS}];
  if(spqHas("goals","winback"))q.push({k:"freq",t:"How often do your regulars usually come in?",sub:"This sets when a customer counts as gone.",o:SPQ_FQ});''',
'''  var W=spqWords(),K=spqKind(),goals=SPQ_GOALS;
  if(spqCat()==="food"){goals=SPQ_GOALS.filter(function(g){return g[0]!=="bigspend";});SPQ.goals=(SPQ.goals||[]).filter(function(g){return g!=="bigspend";});if(!SPQ.goals.length)SPQ.goals=["winback"];}
  if(K==="instore")SPQ.where=["store"];else if(K==="web")SPQ.where=["web"];
  var q=[{k:"goals",multi:true,t:"What do you want Clicktide to do for you?",sub:"Pick all that apply.",o:goals}];
  if(spqHas("goals","winback"))q.push({k:"freq",t:W.often,sub:"This sets when one of your "+W.who+" counts as gone.",o:SPQ_FQ});''')
rep('''  if(spqOfferText())q.push({k:"where",''', '''  if(spqOfferText()&&K==="mixed")q.push({k:"where",''')
rep('''(o.join(" or ")+" on your next visit"''', '''(o.join(" or ")+(spqKind()==="web"?" on your next order":" on your next visit")''')
rep('''placeholder="e.g. brow wax, coffee, car wash"''', '''placeholder="'+spqEsc(spqWords().item)+'"''')
p.write_text(s, encoding="utf-8"); print("applied")
