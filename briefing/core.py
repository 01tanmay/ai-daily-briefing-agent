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
    for key in ("meetings", "important_emails"):
        if any(item["id"] not in ids for item in result[key]):
            raise ValueError(f"Ungrounded {key} entry")


def render_html(result: dict[str, Any]) -> str:
    """Escape external input and allow only validated http(s) links."""
    def link(url: str, label: str) -> str:
        href = url if url.startswith(("https://", "http://")) else ""
        return f'<a href="{escape(href, quote=True)}">{escape(label)}</a>' if href else escape(label)

    def section(title: str, items: list[str]) -> str:
        return f"<h2>{escape(title)}</h2>" + ("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>" if items else "<p>None</p>")

    source_map = {s["id"]: s for key in ("meetings", "important_emails") for s in result[key]}
    # Other cited sources can be injected via `all_sources` for AI-generated actions.
    source_map.update({s["id"]: s for s in result.get("all_sources", [])})
    actions = []
    for a in result["actions"]:
        refs = ", ".join(link(source_map[s]["url"], source_map[s]["title"]) for s in a["source_ids"] if s in source_map)
        actions.append(f"<strong>{escape(a['priority'].upper())}</strong>: {escape(a['text'])} — {refs}")
    meetings = [f"{escape(s['when'])}: {link(s['url'], s['title'])}" for s in result["meetings"]]
    emails = [link(s["url"], s["title"]) for s in result["important_emails"]]
    classifications = result.get("classifications", [])
    completed = [escape(c["summary"]) for c in classifications if c["status"] in {"completed", "informational"}]
    return ("<!doctype html><html><head><meta charset='utf-8'><title>Daily Briefing</title>"
            "<meta name='viewport' content='width=device-width, initial-scale=1'>"
            "<style>body{font:16px/1.55 system-ui,Arial,sans-serif;max-width:760px;margin:35px auto;padding:0 18px;color:#172334}"
            "h1{color:#173d74}h2{margin-top:26px}li{margin:9px 0}a{color:#1556a0}</style></head><body>"
            f"<h1>Daily Briefing — {escape(result['date'])}</h1>"
            + section("Today's meetings", meetings)
            + section("Important emails", emails)
            + f"<p>Mode: {escape(result['mode'])}</p>"
            + (f"<p>AI classified: {result['classified_count']}; failed: {result['failed_count']}</p>" if "failed_count" in result else "")
            + section("Suggested next actions", actions)
            + (section("Completed and informational", completed) if classifications else "")
            + "<p><small>Read-only report. Check linked sources before acting.</small></p></body></html>")
