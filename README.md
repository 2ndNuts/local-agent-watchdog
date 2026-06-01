# local-agent-watchdog

A practical watchdog and recovery kit for running **local-first AI agents** reliably on a personal machine.

This project is intentionally small and operational: it focuses on the failure modes that show up when an AI agent runtime is used every day through remote chat commands, local CLIs, and long-lived session state.

## What it provides

- Telegram-controlled watchdog commands for a local AI agent runtime
- Non-interactive repair/doctor command execution
- Timeout-safe subprocess handling so remote commands cannot hang forever
- Restart runner pattern for keeping the watchdog process alive
- Session recovery notes for corrupted or stuck transcript/session files
- Configuration examples that keep secrets and user-specific paths out of source control

## Why this exists

Local AI agent runtimes are becoming useful for individual developers and small teams, but they often fail in mundane operational ways:

- repair commands ask interactive `Yes / No` questions while being called from a bot
- a health check hangs and blocks the only remote control channel
- a session transcript contains stale provider metadata and every next turn fails
- the runtime needs to be restarted while the user is away from the machine

`local-agent-watchdog` documents and implements reusable guardrails for those cases.

## Repository status

Early-stage OSS extraction from a real local-agent operations setup. The code is being generalized so it can be reused without private chat IDs, personal paths, tokens, or application-specific workflows.

## Quick start

1. Copy `.env.example` to `.env`.
2. Fill in your Telegram bot token and allowed user/chat ID.
3. Adjust the local agent CLI path.
4. Run the watchdog bot.

```bash
python src/watchdog_bot.py
```

For Windows always-on operation, see:

- [`examples/watchdog_runner.ps1`](examples/watchdog_runner.ps1)
- [`docs/doctor-noninteractive-timeout.md`](docs/doctor-noninteractive-timeout.md)

## Core design principles

### 1. No interactive prompts in remote recovery

Remote commands must not ask for stdin. If a command is called from Telegram or another chat surface, it should use non-interactive flags such as:

```text
--yes --non-interactive
```

### 2. Every repair command needs a timeout

A watchdog is useless if its own repair command can hang forever. Long-running commands should return a clear timeout result rather than blocking the bot process indefinitely.

### 3. Keep private runtime state out of source control

Do not commit tokens, chat IDs, private transcripts, local session logs, or personal workflow files. Use `.env.example` and docs with placeholders.

### 4. Prefer reversible recovery

When archiving or cleaning session files, prefer renames/backups over deletion.

## Example use cases

- Run `agent doctor --fix --yes --non-interactive` from a Telegram command without hanging on prompts
- Restart a local agent gateway while away from the machine
- Detect stuck repair commands and report timeout instead of silently freezing
- Keep a watchdog bot alive with a simple runner process
- Document session recovery steps for known runtime failure modes

## Security notes

This project controls local processes from a chat command surface. Treat it as sensitive infrastructure.

Recommended safeguards:

- restrict commands to a single allowed user or chat ID
- never expose the bot token
- avoid broad destructive commands
- log command output, but scrub secrets
- prefer allowlisted commands over arbitrary shell access

## License

MIT
