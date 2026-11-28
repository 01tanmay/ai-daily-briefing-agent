"""Data normalization and deterministic briefing (no credentials required)."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from html import escape
from zoneinfo import ZoneInfo
import json
from typing import Any


@dataclass(frozen=True)
class Source:
    id: str
    kind: str  # email | event
    title: str
    body: str
    when: str
    url: str
    thread_id: str = ""


@dataclass(frozen=True)
class Action:
    priority: str  # high | medium | low
    text: str
    source_ids: list[str]


def load_sources(path: str) -> list[Source]:
    with open(path, encoding="utf-8") as f:
        items = json.load(f)
    return [Source(**item) for item in items]


def dedupe(sources: list[Source]) -> list[Source]:
    """Collapse Gmail threads, keeping the latest source per thread."""
    result: dict[str, Source] = {}
    for src in sorted(sources, key=lambda s: s.when):
        key = f"email:{src.thread_id}" if src.kind == "email" and src.thread_id else f"{src.kind}:{src.id}"
        result[key] = src
    return sorted(result.values(), key=lambda s: (s.kind, s.when, s.id))


def _is_relevant_email(src: Source) -> bool:
    text = f"{src.title} {src.body}".lower()
    cues = ("action required", "please review", "approval", "deadline", "due ", "urgent", "respond", "invoice", "follow up", "confirm", "by today", "by tomorrow")
    return any(cue in text for cue in cues)


def brief(sources: list[Source], day: str, timezone: str = "Asia/Kolkata") -> dict[str, Any]:
    """Rules-only fallback; deliberately does not invent deadlines/actions."""
    today = datetime.strptime(day, "%Y-%m-%d").date()
    tz = ZoneInfo(timezone)
    events: list[Source] = []
    emails: list[Source] = []
    actions: list[Action] = []
    for src in dedupe(sources):
        if src.kind == "event":
            stamp = datetime.fromisoformat(src.when.replace("Z", "+00:00"))
            stamp = stamp.replace(tzinfo=tz) if stamp.tzinfo is None else stamp.astimezone(tz)
            if stamp.date() == today:
                events.append(src)
        elif src.kind == "email" and _is_relevant_email(src):
            emails.append(src)
            text = f"Review: {src.title}"
            priority = "high" if any(w in f"{src.title} {src.body}".lower() for w in ("urgent", "by today", "deadline today")) else "medium"
            actions.append(Action(priority, text, [src.id]))
    events.sort(key=lambda x: x.when)
    order = {"high": 0, "medium": 1, "low": 2}
    actions.sort(key=lambda a: (order[a.priority], a.text))
    return {"date": day, "timezone": timezone, "meetings": [asdict(e) for e in events],
            "important_emails": [asdict(e) for e in emails], "actions": [asdict(a) for a in actions],
            "source_count": len(dedupe(sources)), "mode": "rules"}


def validate_grounding(result: dict[str, Any], sources: list[Source]) -> None:
    """Fail closed on non-existent action citations."""
    ids = {source.id for source in sources}
    for action in result["actions"]:
        refs = action.get("source_ids", [])
        if not refs or any(ref not in ids for ref in refs):
            raise ValueError(f"Ungrounded action: {action!r}")
    for key in ("review", "updates", "classifications", "obligations", "meeting_context"):
        if any(item["source_id"] not in ids for item in result.get(key, [])):
            raise ValueError(f"Ungrounded {key} entry")
    for item in result.get("meeting_context", []):
        if any(ref["source_id"] not in ids for ref in item["related"]):
            raise ValueError("Ungrounded meeting context")
    for key in ("meetings", "important_emails"):
        if any(item["id"] not in ids for item in result[key]):
            raise ValueError(f"Ungrounded {key} entry")


def render_html(result: dict[str, Any]) -> str:
    """Compact, self-contained, escaped dashboard with no external assets."""
    def link(url, label):
        return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>' if url.startswith(("https://", "http://")) else escape(label)

    def section(title, rows):
        return f"<section><h2>{escape(title)}</h2>" + ("".join(f"<div class='item'>{row}</div>" for row in rows) if rows else "<p class='muted'>None</p>") + "</section>"

    def clock(value):
        if len(value) == 10:
            return "All day"
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        tz = ZoneInfo(result["timezone"])
        stamp = stamp.replace(tzinfo=tz) if stamp.tzinfo is None else stamp.astimezone(tz)
        return stamp.strftime("%I:%M %p %Z").lstrip("0")

    sources = {s["id"]: s for key in ("meetings", "important_emails", "all_sources") for s in result.get(key, [])}
    actions = []
    for action in result["actions"]:
        refs = ", ".join(link(sources[i]["url"], sources[i]["title"]) for i in action["source_ids"] if i in sources)
        actions.append(f"<b>{escape(action['priority'].upper())}</b> · {escape(action['text'])}<div class='muted'>{refs}</div>")
    agenda = [f"<b>{escape(clock(s['when']))}</b> · {link(s['url'],s['title'])}" for s in result["meetings"]]
    review = result.get("review", [])
    updates = result.get("updates", [])
    def update_row(s):
        return link(s["url"], s["title"]) + "<div class='muted'>" + escape(s["summary"]) + "</div>"
    grouped = []
    for status, title in (("completed","Completed"),("informational","Informational"),("promotional","Promotional")):
        group = [s for s in updates if s["status"] == status]
        if group:
            details = "".join("<div class='item'>" + update_row(s) + "</div>" for s in group[:5])
            grouped.append(f"<details><summary>{title} ({len(group)})</summary>{details}" + (f"<p>Plus {len(group)-5} more; see JSON.</p>" if len(group)>5 else "") + "</details>")
    obligations = [link(s["url"],s["title"]) + "<div class='muted'>" + escape(" · ".join(s["date_mentions"] + s["amount_mentions"])) + "</div>" for s in result.get("obligations", [])]
    context = [escape(s["title"]) + ": " + ", ".join(link(x["url"],x["title"]) for x in s["related"]) for s in result.get("meeting_context", [])]
    date = datetime.strptime(result["date"], "%Y-%m-%d").strftime("%A, %d %B %Y")
    counts = [("Meetings",len(agenda)),("Suggested actions",len(actions)),("Needs review",len(review)),("AI classified",result.get("classified_count",0))]
    cards = "".join(f"<div><strong>{value}</strong><br>{label}</div>" for label,value in counts)
    summary = f"{len(agenda)} scheduled meetings, {len(actions)} suggested actions and {len(review)} items awaiting clarification."
    return ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>Daily Briefing</title><style>body{margin:0;background:#f1f5f9;color:#172334;font:16px/1.5 system-ui,Arial,sans-serif}main{max-width:850px;margin:auto;padding:24px}header{background:#173d74;color:white;padding:24px;border-radius:14px}h1{margin:0;font-size:30px}h2{font-size:19px;margin:0 0 12px}section{background:white;padding:20px;margin:16px 0;border-radius:12px;border:1px solid #dbe3ee}.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin-top:16px}.stats div{padding:14px;background:white;border-radius:10px}.stats strong{font-size:26px}.item{padding:10px 0;border-bottom:1px solid #e2e8f0;overflow-wrap:anywhere}.muted,footer{color:#53657a;font-size:14px}a{color:#1556a0}details{padding:8px 0}summary{cursor:pointer;font-weight:600}</style></head><body><main>"
            f"<header><div>{escape(date)}</div><h1>Your daily briefing</h1><div>Priorities, schedule and updates</div></header><div class='stats'>{cards}</div>"
            + section("Executive summary",[escape(summary)])
            + section("Today's schedule",agenda)
            + section("Suggested next actions",actions)
            + section("Bill amounts and deadline mentions (verify source)",obligations)
            + section("Possible related meeting emails",context)
            + section("Needs clarification (not tasks)",[update_row(s) for s in review[:8]] + ([f"{len(review)-8} additional items in JSON."] if len(review)>8 else []))
            + section("Completed and other updates",grouped)
            + f"<footer>Mode: {escape(result['mode'])} · AI failures: {result.get('failed_count',0)}. Read-only report; verify source details before acting.</footer></main></body></html>")
