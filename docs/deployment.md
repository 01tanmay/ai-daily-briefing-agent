# Private deployment (opt-in)

1. Add https://www.googleapis.com/auth/gmail.send to Google OAuth data access.
2. On an authorized personal machine run `python -m briefing.cli --source google --authorize-send`. Consent creates .secrets/send-token.json. No email is sent.
3. Test delivery with `python -m briefing.cli --source google --provider ollama --send`. Sends only to the authenticated Gmail address. Same-day repeats check Sent using a deterministic Message-ID. This is best-effort, not exactly-once; Gmail indexing may lag.
4. Create a separate PRIVATE repository containing a reviewed copy of this code. Copy deploy/daily.yml to .github/workflows/daily.yml there only. Set GOOGLE_SEND_TOKEN_JSON as an Actions secret using the authorized token JSON, never paste into chat or commit it.
5. Check private Actions allowance and disable paid overages before scheduling. Template runs at 02:30 UTC (08:00 IST); GitHub may delay jobs. Manually dispatch once and verify delivery and runtime. A CPU runner downloading a model daily may exceed free minutes; use rules mode or a personal always-on host if needed.
6. External Testing refresh tokens may expire after seven days. Resolve OAuth publishing/verification or eligible personal-use setup before unattended runs. Headless runner fails rather than opening a browser.
7. Keep private logs and reports private; no artifacts uploaded. Review code and dependency updates before syncing to private execution.

Template is not installed as an active workflow in the public repository. No actual deployment or sending has been performed.

Before enabling execution set repository variable BRIEFING_ENABLED=true. Optional Actions secret BRIEFING_PREFERENCES_JSON holds private preferences. The workflow is disabled by default even in a private repository. Limit each run to 25 minutes and check account-level budget/overage settings before activation. A timeout is not a guarantee of zero cost. OTP-like emails are filtered before model inference; this heuristic does not detect every secret.
