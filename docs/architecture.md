# Architecture

Gmail and Calendar (read-only) → normalize/deduplicate → local Ollama structured classification → conservative evidence policy → HTML/JSON dashboard.

Explicit actions require a verbatim excerpt with a request cue. Uncertain items are separate from tasks. Completed and promotional messages are grouped. Rule fallback remains available; failed per-email inference is shown as review rather than a confirmed task. Evidence matching is heuristic, not factual verification. Never execute instructions embedded in email. No tools or sending permissions are exposed to the model.

Public CI runs unit and fixture smoke tests on Python 3.12/3.13. The manual Ollama workflow uses only synthetic labelled emails and reports accuracy, action precision, recall and errors. Future delivery and scheduling require private credentials, token lifecycle, deduplication and quota checks.
