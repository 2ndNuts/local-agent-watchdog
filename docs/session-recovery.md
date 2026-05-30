# Session recovery notes

Long-lived local AI agent runtimes often persist transcripts or session state. If a provider returns opaque item IDs, reasoning metadata, tool-call references, or previous-response identifiers, a stale item can make every future turn fail.

## Common symptoms

- A single chat/topic stops responding while other sessions work.
- Every new input fails immediately.
- Logs mention a missing provider item ID or previous response item.
- Resetting the runtime does not help because the corrupted transcript is replayed on the next turn.

## Recovery pattern

1. Identify the failing session key or chat/topic.
2. Back up the current session index and transcript file.
3. Create a fresh session ID and empty transcript for that session only.
4. Do not delete the old transcript; keep it for forensic analysis.
5. If needed, sanitize replay-only provider metadata from the current transcript.
6. Test the affected session with a short message.

## Provider metadata guardrail

If the provider does not persist reasoning items or previous responses, do not replay those items into future requests. A safe transport layer should disable reasoning replay when persistence is unsupported.

Pseudo-rule:

```text
replay_reasoning_items = configured_replay_enabled && provider_supports_store != false
```

## Why this matters

A local agent may run for weeks and accumulate a large transcript. One invalid opaque provider item should not permanently brick the session. Recovery should be scoped, reversible, and explainable.
