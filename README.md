# AI Daily Briefing Agent

A read-only, source-grounded daily assistant that combines Gmail and Google Calendar into an actionable HTML/JSON briefing. Built as a portfolio-friendly, security-conscious starter.

## What works now

- Runs locally from sample data with **no credentials or paid APIs**
- Deduplicates email threads, selects today's events in a configured timezone
- Identifies potentially actionable emails with conservative rules
- Generates `briefing.html` and `briefing.json` with source links
- Optional **Google OAuth read-only** integration (Gmail and primary Calendar)
- Optional **OpenAI structured classification** with citation validation
- Unit tests + GitHub Actions CI

No email is sent, no inbox message is modified, no meeting is changed, and no external server is deployed by this version.

## Quickstart (Python 3.11+)

```bash
python -m unittest discover -s tests -v
python -m briefing.cli --source fixture --date 2026-11-28
open output/briefing.html  # macOS
```

Alternatively install: `pip install -e .` and run `daily-brief`.

## Connect real Gmail and Calendar (optional)

1. Create a Google Cloud project; enable **Gmail API** and **Google Calendar API**.
2. Configure the OAuth consent screen. For personal testing, add your account as a test user if necessary.
3. Create a **Desktop app** OAuth client and download the JSON to the repository root as `credentials.json`.
4. Run:

```bash
python -m pip install -e '.[google]'
python -m briefing.cli --source google
```

Browser consent is required on the first run. A local refresh token is stored at `.secrets/token.json` (gitignored; never commit or upload it). The OAuth scopes allow read-only Gmail and Calendar access. Gmail uses message metadata + snippet, not full message body. The default email query covers the target date plus two days of lookback and up to 50 messages. **Google's OAuth app testing mode and restricted Gmail scopes may impose additional verification/refresh-token constraints for production use.**

## Enable AI prioritization (optional)

```bash
python -m pip install -e '.[ai]'
export OPENAI_API_KEY='your-key-here'
python -m briefing.cli --source fixture --date 2026-11-28 --ai
# With Google data: python -m pip install -e '.[google,ai]' && python -m briefing.cli --source google --ai
```

The model receives message subjects and short snippets only, not complete emails. Model output is schema-validated; unknown source IDs cause failure. AI can still misinterpret an email, so review every suggested action at its source.

## Architecture

```text
Gmail API (read-only) ─────┐
                           ├─ normalize & dedupe ── filter/classify ── validate citations ── HTML + JSON
Calendar API (read-only) ─┘                                  │
                                                optional OpenAI model
```

## Roadmap

- **v0.1 (this repo):** fixture runner, Google OAuth, AI classification, HTML/JSON, tests.
- **v0.2:** severity/time evaluation, separate source retrieval window, richer thread deduplication, evaluations using labelled fixtures, improved HTML styling.
- **v0.3:** secure, opt-in email delivery (SES) and AWS Lambda/EventBridge 08:00 Asia/Kolkata, production credential lifecycle, CloudWatch alarms, IaC (SAM/Terraform), deployment docs.
- **v0.4:** feedback, cost/latency reporting, multi-calendar, cross-source task deduplication.

## Security decisions

Never commit `credentials.json`, local tokens, `.env` or real email contents. Don't publish actual briefing output from personal accounts. Run against fixture data in public CI. The AI model receives only short snippets and subjects; if that is still too sensitive, use rules mode only. The report contains links to source systems but needs their regular permissions to open. Google refresh-token storage for a scheduled cloud process requires a separate secure design; desktop OAuth is **not** a production Lambda authentication strategy.

## Public repo notes

Use synthetic fixtures. Add screenshots of the sample HTML, an architecture diagram, test and evaluation results, and a deployment design once implemented. See `docs/architecture.md`.
