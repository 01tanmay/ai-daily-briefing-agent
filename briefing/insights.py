"""Bounded read-only enrichment; extract mentions rather than invent obligations."""
import re
from .core import dedupe
AMOUNT = re.compile(r"(?:₹|INR\s*|Rs\.?\s*)\s*\d[\d,]*(?:\.\d{1,2})?", re.I)
DUE = re.compile(r"\b(?:due(?: date)?|deadline|pay by|respond by)\s*(?:is\s*|:\s*|on\s*)?(?:today|tomorrow|\d{4}-\d{2}-\d{2}|\d{1,2}\s+[A-Za-z]{3,9}(?:\s+\d{4})?)\b", re.I)
FINANCE = re.compile(r"\b(?:bill|invoice|payment|balance|statement)\b", re.I)
WORDS = re.compile(r"[a-z0-9]{4,}")
STOP = {"please","review","meeting","today","tomorrow","with","your","from","about","follow","required"}

def enrich(result, sources, preferences):
    by_id = {s.id:s for s in dedupe(sources)}
    keywords = [k.casefold() for k in preferences.get("priority_keywords", []) if isinstance(k,str) and k.strip()]
    for action in result["actions"]:
        text = " ".join(by_id[i].title + " " + by_id[i].body for i in action["source_ids"] if i in by_id)
        action["preferred"] = any(k in text.casefold() for k in keywords)
    result["actions"].sort(key=lambda a: ({"high":0,"medium":1,"low":2}[a["priority"]], not a["preferred"]))
    review = result.setdefault("review", [])
    seen = {x["source_id"] for x in review} | {ref for a in result["actions"] for ref in a["source_ids"]}
    for entry in result.get("updates", []):
        s = by_id.get(entry["source_id"])
        if not s or s.id in seen or entry["status"] != "informational":
            continue
        title = s.title.casefold()
        if FINANCE.search(title) or any(k in title for k in keywords):
            review.append({"source_id":s.id,"title":s.title,"url":s.url,"summary":"Relevant financial or preferred-topic update; no confirmed task."})
            seen.add(s.id)
    review.sort(key=lambda x: not any(k in x["title"].casefold() for k in keywords))
    obligations = []
    for action in result["actions"]:
        for i in action["source_ids"]:
            s = by_id.get(i)
            if not s or s.kind != "email": continue
            text = s.title + "\n" + s.body
            dates = list(dict.fromkeys(DUE.findall(text)))
            amounts = list(dict.fromkeys(AMOUNT.findall(text))) if FINANCE.search(text) else []
            if dates or amounts:
                obligations.append({"source_id":i,"title":s.title,"url":s.url,"date_mentions":dates,"amount_mentions":amounts})
    for entry in review:
        s = by_id.get(entry["source_id"])
        if not s or s.kind != "email" or any(x["source_id"] == s.id for x in obligations):
            continue
        text = s.title + "\n" + s.body
        dates = list(dict.fromkeys(DUE.findall(text)))
        amounts = list(dict.fromkeys(AMOUNT.findall(text))) if FINANCE.search(text) else []
        if dates or amounts:
            obligations.append({"source_id":s.id,"title":s.title,"url":s.url,"date_mentions":dates,"amount_mentions":amounts})
    result["obligations"] = obligations
    context = []
    for event in result["meetings"]:
        terms = set(WORDS.findall(event["title"].lower())) - STOP
        matches = [{"source_id":s.id,"title":s.title,"url":s.url} for s in by_id.values()
                   if s.kind=="email" and len(terms & set(WORDS.findall(s.title.lower()))) >= 2]
        if matches:
            context.append({"source_id":event["id"],"title":event["title"],"url":event["url"],"related":matches[:3]})
    result["meeting_context"] = context
    return result
