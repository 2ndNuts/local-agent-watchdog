"""Minimal Telegram watchdog for a local AI agent runtime.

This file is intentionally generic. Configure it through environment variables
or a .env file copied from .env.example.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes


load_dotenv()

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
ALLOWED_TELEGRAM_ID = os.environ.get("ALLOWED_TELEGRAM_ID", "")
AGENT_CLI = os.environ.get("AGENT_CLI", "openclaw")
DOCTOR_TIMEOUT_SECONDS = int(os.environ.get("DOCTOR_TIMEOUT_SECONDS", "180"))


@dataclass
class CommandResult:
    args: list[str]
    returncode: int
    stdout: str
    stderr: str

    @property
    def output(self) -> str:
        text = (self.stdout or "") + (self.stderr or "")
        return text.strip() or "(no output)"


def clip_message(text: str, limit: int = 3900) -> str:
    return text if len(text) <= limit else text[:limit] + "\n...(truncated)"


def is_allowed(update: Update) -> bool:
    if not ALLOWED_TELEGRAM_ID:
        return False
    allowed = str(ALLOWED_TELEGRAM_ID)
    chat_id = str(update.effective_chat.id) if update.effective_chat else ""
    user_id = str(update.effective_user.id) if update.effective_user else ""
    return chat_id == allowed or user_id == allowed


def run_agent_timeout(args: list[str], timeout: int) -> CommandResult:
    cmd = [AGENT_CLI, *args]
    try:
        completed = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return CommandResult(cmd, completed.returncode, completed.stdout or "", completed.stderr or "")
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout if isinstance(exc.stdout, str) else ((exc.stdout or b"").decode("utf-8", "replace"))
        stderr = exc.stderr if isinstance(exc.stderr, str) else ((exc.stderr or b"").decode("utf-8", "replace"))
        timeout_msg = f"\n[timeout] {' '.join(cmd)} exceeded {timeout}s and was interrupted"
        return CommandResult(cmd, 124, stdout or "", ((stderr or "") + timeout_msg).strip())


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update):
        return
    await update.message.reply_text("watchdog online")


async def doctor(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Run a non-interactive repair command with a hard timeout.

    The important part is `--yes --non-interactive`: a bot cannot answer stdin
    prompts such as "Archive orphan transcript files? > Yes / No".
    """
    if not is_allowed(update):
        return

    await update.message.reply_text("running doctor/repair in non-interactive mode...")
    result = run_agent_timeout(
        ["doctor", "--fix", "--yes", "--non-interactive"],
        timeout=DOCTOR_TIMEOUT_SECONDS,
    )
    output = clip_message(result.output)

    if result.returncode == 124:
        await update.message.reply_text(
            f"doctor timed out after {DOCTOR_TIMEOUT_SECONDS}s and was interrupted:\n\n{output}"
        )
    elif result.returncode != 0:
        await update.message.reply_text(
            f"doctor failed with exit code {result.returncode}:\n\n{output}"
        )
    else:
        await update.message.reply_text(f"doctor completed:\n\n{output}")


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update):
        return
    result = run_agent_timeout(["status"], timeout=30)
    await update.message.reply_text(clip_message(result.output))


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is required")
    if not ALLOWED_TELEGRAM_ID:
        raise RuntimeError("ALLOWED_TELEGRAM_ID is required")

    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("doctor", doctor))
    app.run_polling()


if __name__ == "__main__":
    main()
