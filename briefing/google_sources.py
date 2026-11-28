"""Optional, read-only Google OAuth connectors. OAuth token stored locally only."""
from __future__ import annotations
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo
from pathlib import Path
import base64
from email.utils import parsedate_to_datetime
from .core import Source

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly", "https://www.googleapis.com/auth/calendar.readonly"]


def get_services(credentials_file: str = "credentials.json", token_file: str = ".secrets/token.json"):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    token_path = Path(token_file)
    creds = Credentials.from_authorized_user_file(str(token_path), SCOPES) if token_path.exists() else None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            creds = InstalledAppFlow.from_client_secrets_file(credentials_file, SCOPES).run_local_server(port=0)
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(creds.to_json(), encoding="utf-8")
        token_path.chmod(0o600)
    return build("gmail", "v1", credentials=creds), build("calendar", "v3", credentials=creds)


def fetch_google_sources(day: str, timezone: str = "Asia/Kolkata", lookback_days: int = 2, max_messages: int = 50) -> list[Source]:
    gmail, calendar = get_services()
    tz = ZoneInfo(timezone)
    target = datetime.strptime(day, "%Y-%m-%d").date()
    start = datetime.combine(target, time.min, tz)
    end = start + timedelta(days=1)
    result: list[Source] = []
    response = calendar.events().list(calendarId="primary", timeMin=start.isoformat(), timeMax=end.isoformat(),
                                      singleEvents=True, orderBy="startTime", maxResults=250).execute()
    while True:
        for item in response.get("items", []):
            if item.get("status") == "cancelled":
                continue
            when = item.get("start", {}).get("dateTime") or item.get("start", {}).get("date", "") + "T00:00:00"
            result.append(Source(id="event:" + item["id"], kind="event", title=item.get("summary", "Untitled event"),
                                 body=item.get("description", "")[:1500], when=when,
                                 url=item.get("htmlLink", "")))
        token = response.get("nextPageToken")
        if not token:
            break
        response = calendar.events().list(calendarId="primary", timeMin=start.isoformat(), timeMax=end.isoformat(),
                                          singleEvents=True, orderBy="startTime", maxResults=250, pageToken=token).execute()
    query = f"after:{(target - timedelta(days=lookback_days)).isoformat()} before:{(target + timedelta(days=1)).isoformat()} -in:spam -in:trash"
    response = gmail.users().messages().list(userId="me", q=query, maxResults=max_messages).execute()
    for item in response.get("messages", []):
        msg = gmail.users().messages().get(userId="me", id=item["id"], format="metadata",
                                           metadataHeaders=["Subject", "Date"]).execute()
        headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
        millis = msg.get("internalDate")
        when = datetime.fromtimestamp(int(millis) / 1000, tz=ZoneInfo("UTC")).isoformat() if millis else start.isoformat()
        thread_id = msg.get("threadId", item["id"])
        result.append(Source(id="email:" + item["id"], kind="email", title=headers.get("subject", "(no subject)"),
                             body=msg.get("snippet", "")[:800], when=when,
                             url=f"https://mail.google.com/mail/u/0/#all/{thread_id}", thread_id=thread_id))
    return result
