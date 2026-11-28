"""Opt-in self-delivery with best-effort sent-mail duplicate checking."""
import base64
import hashlib
from email.message import EmailMessage
from email.utils import parseaddr

def deliver(gmail, result, html):
    users = gmail.users()
    recipient = users.getProfile(userId="me").execute()["emailAddress"]
    if not recipient or parseaddr(recipient)[1] != recipient or "@" not in recipient:
        raise ValueError("Invalid authenticated mailbox")
    key = hashlib.sha256((recipient.lower()+"|"+result["date"]).encode()).hexdigest()[:32]
    message_id = f"daily-briefing-{key}@briefing.invalid"
    existing = users.messages().list(userId="me",q=f"in:sent rfc822msgid:{message_id}",maxResults=1).execute()
    if existing.get("messages"):
        return "already_sent"
    message = EmailMessage()
    message["To"] = recipient
    message["Subject"] = "AI Daily Briefing — " + result["date"]
    message["Message-ID"] = "<"+message_id+">"
    message.set_content(f"Daily briefing: {len(result['meetings'])} meetings, {len(result['actions'])} suggested actions. View the HTML alternative.")
    message.add_alternative(html,subtype="html")
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii")
    users.messages().send(userId="me",body={"raw":raw}).execute()
    return "sent"
