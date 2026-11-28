# AI Daily Briefing Agent

A read-only, source-grounded daily assistant that combines Gmail and Google Calendar into an actionable HTML/JSON briefing. Built as a portfolio-friendly, security-conscious starter.

## What works now

- Runs locally from sample data with **no credentials or paid APIs**
- Deduplicates email threads, selects today's events in a configured timezone
- Identifies potentially actionable emails with conservative rules
- Generates `briefing.html` and `briefing.json` with source links
- Optional **Google OAuth read-only** integration (Gmail and primary Calendar)
- Optional **local Ollama classification** with evidence checks and separate uncertainty queue
- Unit tests + GitHub Actions CI

Default mode never sends email or modifies calendar events. Explicit self-delivery is available; deployment is opt-in.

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

## Local AI and testing

Install Ollama and pull `llama3.2:3b` (optional comparison: `qwen3.5:4b`). No paid API key is needed.

```bash
bash scripts/test.sh
python -m briefing.cli --source fixture --date 2026-11-28 --provider ollama
python -m scripts.evaluate --model llama3.2:3b
```

Use `--source google` only on an authorized personal environment. Uncertain emails are review items, not tasks. AI actions require an exact source excerpt with an explicit request cue. This conservative heuristic can miss valid actions; the evaluation reports accuracy, action precision and recall. Public CI uses synthetic data only. A manual Ollama evaluation workflow compares models on GitHub runners.

## Architecture

```text
Gmail API (read-only) ─────┐
                           ├─ normalize & dedupe ── filter/classify ── validate citations ── HTML + JSON
Calendar API (read-only) ─┘                                  │
                                                local Ollama + decision policy
```

## Delivery and private scheduling

See [deployment instructions](docs/deployment.md). Use `--authorize-send` for separate consent, then `--send` for delivery to your authenticated mailbox only. Optional `--preferences preferences.local.json` accepts `priority_keywords` to rank equal-priority actions. Bill amounts and deadlines are literal mentions, not verified outstanding balances. Related meeting emails use conservative subject overlap. No model is given sending privileges.

## Security decisions

Never commit `credentials.json`, local tokens, `.env` or real email contents. Don't publish actual briefing output from personal accounts. Run against fixture data in public CI. The AI model receives only short snippets and subjects; if that is still too sensitive, use rules mode only. The report contains links to source systems but needs their regular permissions to open. Google refresh-token storage for a scheduled cloud process requires a separate secure design; desktop OAuth is **not** a production Lambda authentication strategy.

## Public repo notes

Use synthetic fixtures. Add screenshots of the sample HTML, an architecture diagram, test and evaluation results, and a deployment design once implemented. See `docs/architecture.md`.

Email delivery uses a separate compact inline-CSS template (`output/briefing-email.html`). Local preferences are automatically loaded when present; relevant informational emails may appear in the review queue without becoming tasks. Synthetic model benchmarking runs when the evaluation workflow or dataset changes, and can also be started manually.
