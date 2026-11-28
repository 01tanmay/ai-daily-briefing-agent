"""CLI: sample-first workflow, optional read-only Google + AI integration."""
import argparse
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import json
from time import perf_counter
from .insights import enrich
from .email_render import render_email
from .privacy import sensitive
from .core import load_sources, brief, render_html, validate_grounding


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate source-linked daily briefing")
    parser.add_argument("--source", choices=["fixture", "google"], default="fixture")
    parser.add_argument("--ai", action="store_true", help="Deprecated: cloud AI disabled")
    parser.add_argument("--provider", choices=["rules", "ollama"], default="rules")
    parser.add_argument("--model", default="llama3.2:3b")
    parser.add_argument("--date", default=None, help="YYYY-MM-DD (defaults to today's date in --timezone)")
    parser.add_argument("--timezone", default="Asia/Kolkata")
    parser.add_argument("--fixture", default=str(Path(__file__).parent.parent / "fixtures" / "sample_sources.json"))
    parser.add_argument("--output", default="output")
    parser.add_argument("--preferences")
    parser.add_argument("--send", action="store_true", help="Send to authenticated mailbox only")
    parser.add_argument("--noninteractive", action="store_true")
    parser.add_argument("--authorize-send", action="store_true", help="Consent only; no email sent")
    args = parser.parse_args()
    started = perf_counter()
    if (args.send or args.authorize_send) and args.source != "google":
        parser.error("Sending requires --source google")
    if args.authorize_send and args.send:
        parser.error("Authorize separately from sending")
    try:
        path = Path(args.preferences or "preferences.local.json")
        preferences = json.loads(path.read_text()) if args.preferences or path.exists() else {}
    except (OSError, ValueError):
        parser.error("Cannot read preferences JSON; check the file path and syntax")
    if not isinstance(preferences, dict) or not isinstance(preferences.get("priority_keywords", []), list):
        parser.error("Preferences must be a JSON object")
    services = None
    day = args.date or datetime.now(ZoneInfo(args.timezone)).date().isoformat()
    if args.ai:
        parser.error("Legacy cloud AI mode is disabled; use --provider ollama")
    if args.source == "google":
        from .google_sources import fetch_google_sources, get_services
        services = get_services(send=args.send or args.authorize_send, noninteractive=args.noninteractive)
        if args.authorize_send:
            print("Google send authorization ready; no email sent")
            return
        sources = fetch_google_sources(day, args.timezone, services=services)
    else:
        sources = load_sources(args.fixture)
    excluded = sum(sensitive(s) for s in sources)
    sources = [s for s in sources if not sensitive(s)]
    if args.provider == "ollama":
        from .ollama_provider import ollama_brief
        try:
            result = ollama_brief(sources, day, args.timezone, args.model)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"Ollama failed ({type(exc).__name__}); using rules fallback")
            result = brief(sources, day, args.timezone)
            result["mode"] = "rules_fallback"
    else:
        result = brief(sources, day, args.timezone)
    enrich(result, sources, preferences)
    result["privacy_filtered_count"] = excluded
    result["metrics"] = {"elapsed_seconds": round(perf_counter()-started, 3), "source_count": result["source_count"]}
    validate_grounding(result, sources)
    dest = Path(args.output)
    dest.mkdir(parents=True, exist_ok=True)
    html = render_html(result)
    (dest / "briefing.html").write_text(html, encoding="utf-8")
    (dest / "briefing.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    email_html = render_email(result)
    (dest / "briefing-email.html").write_text(email_html, encoding="utf-8")
    if args.send:
        from .delivery import deliver
        print("Delivery: " + deliver(services[0], result, email_html))
    print(f"Created {dest / 'briefing.html'} and {dest / 'briefing.json'} ({len(result['actions'])} actions; mode={result['mode']})")


if __name__ == "__main__":
    main()
