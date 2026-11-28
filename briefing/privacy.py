"""Conservative subject/snippet filtering and review routing."""
import re

OTP = re.compile(r"\b(?:otp|one[- ]time (?:password|passcode|code)|verification code|authentication code|login code|security code)\b", re.I)
INCIDENT = re.compile(r"\b(?:security alert|suspicious (?:activity|sign.in|login)|unauthori[sz]ed|unusual sign.in|account compromised)\b", re.I)
SERVICE = re.compile(r"\b(?:going to be paused|will be (?:paused|suspended|disabled|deleted)|scheduled (?:suspension|deletion)|service suspension)\b", re.I)
DEBIT = re.compile(r"\b(?:sip debit|upcoming debit|autopay reminder|debit date reminder)\b", re.I)
ROUTINE = re.compile(r"\b(?:funds/securities balance|balance notification|monthly (?:bank )?statement)\b", re.I)

def sensitive(source):
    if source.kind != "email":
        return False
    return bool(OTP.search(source.title) or OTP.search(source.body))

def review_hint(title):
    if INCIDENT.search(title):
        return ("Security", "high", "Check whether the reported activity is yours using the provider's official app or website.")
    if SERVICE.search(title):
        return ("Technology", "high", "Possible service interruption; verify the deadline and prevention options in the provider dashboard.")
    if DEBIT.search(title):
        return ("Finance", "medium", "Upcoming debit reminder; check the date and available funds if applicable.")
    return None

def category(title):
    if re.search(r"\b(?:bill|invoice|payment|bank|sip|debit|balance|insurance|securities)\b",title,re.I): return "Finance"
    if re.search(r"\b(?:course|career|interview|certification|training)\b",title,re.I): return "Career & learning"
    if re.search(r"\b(?:flight|hotel|travel|booking|train)\b",title,re.I): return "Travel"
    if re.search(r"\b(?:project|server|cloud|deployment|repository|supabase)\b",title,re.I): return "Technology"
    return "Other"
