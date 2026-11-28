"""CLI: sample-first workflow, optional read-only Google + AI integration."""
import argparse
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import json
from .core import load_sources, brief, render_html, validate_grounding


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate source-linked daily briefing")
    parser.add_argument("--source", choices=["fixture", "google"], default="fixture")
    parser.add_argument("--ai", action="store_true", help="Use OpenAI classification (requires key and optional dependencies)")
    parser.add_argument("--date", default=None, help="YYYY-MM-DD (defaults to today's date in --timezone)")
    parser.add_argument("--timezone", default="Asia/Kolkata")
    parser.add_argument("--fixture", default=str(Path(__file__).parent.parent / "fixtures" / "sample_sources.json"))
    parser.add_argument("--output", default="output")
    args = parser.parse_args()
    day = args.date or datetime.now(ZoneInfo(args.timezone)).date().isoformat()
    if args.source == "google":
        from .google_sources import fetch_google_sources
        sources = fetch_google_sources(day, args.timezone)
    else:
        sources = load_sources(args.fixture)
    if args.ai:
        from .ai import ai_brief
        result = ai_brief(sources, day, args.timezone)
    else:
        result = brief(sources, day, args.timezone)
    validate_grounding(result, sources)
    dest = Path(args.output)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "briefing.html").write_text(render_html(result), encoding="utf-8")
    (dest / "briefing.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Created {dest / 'briefing.html'} and {dest / 'briefing.json'} ({len(result['actions'])} actions)")


if __name__ == "__main__":
    main()
