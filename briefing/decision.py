"""Conservative presentation policy; evidence is necessary, not sufficient."""
import re
from .privacy import review_hint, ROUTINE

REQUEST = re.compile(r"\b(action required|approval required|please (?:approve|review|respond|confirm|pay|submit|complete|register)|(?:payment|transaction) (?:failed|declined)|(?:bill|payment|balance) (?:is )?due|due (?:today|tomorrow|on|by)|deadline|closing today|rescheduled|cancelled|canceled|overdue)\b", re.I)
DONE = re.compile(r"\b(payment (?:was |is )?successful|payment (?:received|confirmed|completed)|paid successfully|order delivered|delivery completed)\b", re.I)
PROMO = re.compile(r"\b(discount|flash sale|exclusive offer|limited time offer|shop now|cashback offer|% off)\b", re.I)
INFO = re.compile(r"\b(newsletter|monthly (?:bank )?statement|weekly digest)\b", re.I)

def decide(source, item):
    item = dict(item)
    subject = source.title
    data = subject[:250] + "\n" + source.body[:1000]
    evidence = item.get("evidence", "").strip()
    explicit = bool(REQUEST.search(data))
    if review_hint(subject) and not DONE.search(subject):
        category, priority, summary = review_hint(subject)
        item.update(status="uncertain", priority=priority, summary=summary, suggested_action="")
    elif not explicit and ROUTINE.search(subject):
        item.update(status="informational", priority="low", suggested_action="")
    elif not explicit and DONE.search(subject):
        item.update(status="completed", priority="low", suggested_action="")
    elif not explicit and (PROMO.search(subject) or re.search(r"\d+\s*%\s*off", subject, re.I)):
        item.update(status="promotional", priority="low", suggested_action="")
    elif not explicit and INFO.search(subject):
        item.update(status="informational", priority="low", suggested_action="")
    elif item["status"] != "action_required" and REQUEST.search(subject) and not (DONE.search(subject) or PROMO.search(subject) or INFO.search(subject)) and not re.search(r"\b(no action required|not required|already paid|no longer|example|newsletter)\b", data, re.I):
        item.update(status="uncertain", priority="medium", suggested_action="")
    elif item["status"] == "action_required":
        if not evidence or evidence not in data or not REQUEST.search(evidence) or re.search(r"\b(no action required|not required|already paid|no longer|example)\b", evidence, re.I):
            item.update(status="uncertain", priority="low", suggested_action="")
        else:
            # Never surface model-authored commands as an instruction to execute.
            item["suggested_action"] = "Review the explicit request in the original email: " + evidence[:180]
    if item["status"] != "action_required":
        item["suggested_action"] = ""
    return item
