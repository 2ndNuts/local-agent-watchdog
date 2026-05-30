# Non-interactive doctor/repair commands

## Problem

A local agent CLI may ask for confirmation during a repair command:

```text
Archive orphan transcript files in ~/.agent/sessions?
This only renames them to *.deleted.<timestamp>.
> Yes / No
```

This is fine in an interactive terminal, but it breaks when the command is triggered by a Telegram bot or another remote control surface. The bot cannot answer stdin, so the command appears to hang.

## Pattern

Use both of these safeguards:

1. Run repair commands in non-interactive mode.
2. Add a hard timeout around the subprocess.

Example:

```python
result = run_agent_timeout(
    ["doctor", "--fix", "--yes", "--non-interactive"],
    timeout=180,
)
```

## Timeout semantics

A timeout should not crash the bot handler. Return a normal command result with a sentinel exit code such as `124`:

```text
[timeout] agent doctor --fix --yes --non-interactive exceeded 180s and was interrupted
```

This lets the bot report the failure and keep accepting future commands.

## Why 180 seconds?

Short timeouts such as 30-45 seconds can interrupt legitimate work, especially when the repair command archives many transcript/session files. A 180-second timeout is long enough for ordinary repairs while still preventing indefinite hangs.

## Safety note

`--yes` should only be used for commands whose behavior is understood and reversible. Prefer archive/rename operations over deletion.
