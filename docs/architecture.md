# Architecture and execution boundaries

## MVP

The orchestrator runs once per request. Sources are normalized into `{id, kind, title, body, when, url, thread_id}`. Thread dedupe occurs before the deterministic briefing. The Google connector requests read-only OAuth scopes and retrieves calendar event information and Gmail metadata/snippets; it never writes to either system.

Rules mode provides a no-cost fallback. Optional AI mode returns typed `actions[]` and `important_email_ids[]`. Python rejects nonexistent source IDs and unsupported priority strings. Every displayed action has an associated source link; interpretive accuracy still requires user review.

## Future AWS deployment (not yet implemented)

```text
EventBridge Scheduler (08:00 Asia/Kolkata)
                |
           AWS Lambda
          /    |    \\
    Gmail   Calendar  Secrets Manager
          \    |    /
         Normalize/dedupe
                |
           OpenAI/Bedrock
                |
      Schema + evidence checks
                |
       HTML email via SES
                |
           CloudWatch
```

For cloud deployment, explicitly design a renewable Google credential strategy; encrypt tokens, restrict IAM and secret access, monitor OAuth failures, and avoid recording email contents in logs. SES sender/recipient verification and sandbox limits must be handled in the deployment plan. Guard against duplicates using a run ID per date and recipient. No auto-replies or calendar modifications.

## Suggested quality gates

- Recall/precision of urgent-email selection on labelled synthetic cases
- Every action cites existing source IDs (target 100%)
- No duplicate thread-derived actions
- Deterministic output for fixture mode
- Graceful fail-closed behavior on invalid LLM output
- Timezone boundaries including DST for supported locations
- Costs and processing latency tracked in production
