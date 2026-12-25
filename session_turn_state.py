"""Shared "is a turn open" / "was a prompt just injected" judgment (T-261213-060).

Imported by both the Telegram bridge and the Slack bridge, so it must not
import either of them.  Stdlib only.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from pathlib import Path
from typing import Any

INJECT_MARKER_PATH = Path(
    os.environ.get("CLB_INJECT_MARKER") or "~/.local/state/claude-telegram-bridge/claude-last-inject.json"
).expanduser()
INJECT_MARKER_WINDOW_SECONDS = 15.0
IDLE_CLOSE_SECONDS = 30.0
TAIL_START_BYTES = 262144
TAIL_MAX_BYTES = 4 * 1024 * 1024

# Same text clb.is_native_interruption matches; copied to avoid importing clb.
INTERRUPTION_PREFIX = "[Request interrupted by user"
# Local slash-command records (clb LOCAL_COMMAND_CONTENT_PREFIXES); copied, not imported.
LOCAL_COMMAND_STDOUT_PREFIX = "<local-command-stdout>"  # local command ran, no model turn follows
LOCAL_COMMAND_CAVEAT_PREFIX = "<local-command-caveat>"  # bookkeeping only
# Built-ins that finish inside Claude Code and do not start a model turn (T-261221-068).
# compact is absent on purpose: a summary turn follows it. Skill commands (/todo, /review)
# are absent too: a model turn follows those.
NO_MODEL_TURN_COMMANDS = frozenset({
    "add-dir",
    "clear",
    "config",
    "context",
    "cost",
    "doctor",
    "exit",
    "fast",
    "help",
    "hooks",
    "ide",
    "login",
    "logout",
    "mcp",
    "memory",
    "model",
    "permissions",
    "release-notes",
    "resume",
    "status",
    "terminal-setup",
    "theme",
    "usage",
    "vim",
})
_COMMAND_NAME_AT_START = re.compile(r"^<command-name>/([^<\s]+)</command-name>")


def write_inject_marker(who: str, *, now: float, path: Path = INJECT_MARKER_PATH) -> None:
    """Record that `who` just typed a prompt. 0600, atomic, never raises."""
    tmp = None
    try:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump({"who": who, "ts": float(now)}, fh)
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
        tmp = None
    except Exception:
        pass
    finally:
        if tmp is not None:
            try:
                os.unlink(tmp)
            except Exception:
                pass


def inject_marker_fresh(
    *, now: float, path: Path = INJECT_MARKER_PATH,
    window: float = INJECT_MARKER_WINDOW_SECONDS,
    ignore_who: str | None = None,
) -> bool:
    """A marker written by `ignore_who` (the asking door's own paste) does not count."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if ignore_who is not None and data.get("who") == ignore_who:
            return False
        ts = data["ts"]
        if isinstance(ts, bool) or not isinstance(ts, (int, float)):
            return False
        return 0 <= now - float(ts) < window
    except Exception:
        return False


def read_tail_records(transcript: Path, max_bytes: int = 262144) -> list[dict]:
    """Complete JSON lines within the last max_bytes of the transcript."""
    try:
        with open(transcript, "rb") as fh:
            size = fh.seek(0, os.SEEK_END)
            start = max(0, size - max_bytes)
            fh.seek(start)
            data = fh.read()
    except OSError:
        return []
    lines = data.split(b"\n")
    if start > 0:
        lines = lines[1:]  # first line may be cut mid-record
    records: list[dict] = []
    for raw in lines:
        raw = raw.strip()
        if not raw:
            continue
        try:
            rec = json.loads(raw)
        except ValueError:
            continue
        if isinstance(rec, dict):
            records.append(rec)
    return records


def _blocks(content: Any) -> list[dict]:
    if isinstance(content, list):
        return [b for b in content if isinstance(b, dict)]
    return []


def _text(content: Any) -> str:
    if isinstance(content, str):
        return content
    return "".join(
        b.get("text", "") for b in _blocks(content)
        if b.get("type") == "text" and isinstance(b.get("text"), str)
    )


def _user_event(rec: dict) -> tuple[str, str] | None:
    """The one prompt judgement shared by last_turn_open and meeting_turn_hold.

    None = not a main-thread user record. Otherwise (kind, text): kind is "tool_result"
    (tool output feeding the same turn), "ignore" (local-command caveat), "close"
    (interruption / local command output / built-in command with no model turn)
    or "prompt" (human prompt, including a skill slash command).
    """
    if rec.get("isSidechain") or rec.get("isMeta") or rec.get("isCompactSummary"):
        return None
    message = rec.get("message")
    if not isinstance(message, dict) or rec.get("type") != "user":
        return None
    content = message.get("content")
    blocks = _blocks(content)
    if blocks and all(b.get("type") == "tool_result" for b in blocks):
        return "tool_result", ""
    text = _text(content).strip()
    if text.startswith(LOCAL_COMMAND_CAVEAT_PREFIX):
        return "ignore", text
    if text.startswith((INTERRUPTION_PREFIX, LOCAL_COMMAND_STDOUT_PREFIX)):
        return "close", text
    command = _COMMAND_NAME_AT_START.match(text)
    if command and command.group(1) in NO_MODEL_TURN_COMMANDS:
        return "close", text
    return "prompt", text


def _local_command_result_parent(rec: dict) -> str | None:
    """uuid of the slash command whose local result this system record carries, else None.

    Claude Code 2.1.35x writes a local command's result either as a user record or as this
    system record, chained to the command record. It covers built-ins missing from
    NO_MODEL_TURN_COMMANDS (T-261223-080).
    """
    if rec.get("type") != "system" or rec.get("subtype") != "local_command":
        return None
    content = rec.get("content")
    if not isinstance(content, str) or not content.lstrip().startswith(LOCAL_COMMAND_STDOUT_PREFIX):
        return None
    parent = rec.get("parentUuid")
    return parent if isinstance(parent, str) and parent else None


def last_turn_open(records: list[dict]) -> bool:
    """True when the newest main-thread record leaves a turn unfinished."""
    open_ = False
    command_uuid = None  # newest record, when it is a slash command still counted as a prompt
    open_before_command = False
    for rec in records:
        if rec.get("isSidechain") or rec.get("isMeta") or rec.get("isCompactSummary"):
            continue
        result_parent = _local_command_result_parent(rec)
        if result_parent is not None and result_parent == command_uuid:
            # The command ran locally. A turn that was open before it is still open.
            open_ = open_before_command
            command_uuid = None
            continue
        message = rec.get("message")
        if not isinstance(message, dict):
            continue
        kind = rec.get("type")
        if kind == "user":
            event = _user_event(rec)
            if event is None or event[0] == "ignore":
                continue
            is_command = event[0] == "prompt" and _COMMAND_NAME_AT_START.match(event[1])
            command_uuid = rec.get("uuid") if is_command else None
            open_before_command = open_
            open_ = event[0] != "close"
        elif kind == "assistant":
            command_uuid = None
            if rec.get("isApiErrorMessage"):
                open_ = False
            elif message.get("stop_reason") == "end_turn" and _text(message.get("content")).strip():
                open_ = False
            else:
                open_ = True
    return open_


# 회의 차례 보호 (T-261213-060 Task 9) — 회의 답 직후 60초는 슬랙 입구가 새 글을 넣지 않는다.
MEETING_PROMPT_MARK = "[AGENT-MEETING MEETING_REPLY_"
MEETING_TURN_GRACE_SECONDS = 60.0
# Claude Code stores one long prompt inside a complete paste wrapper. Copy of agent_meeting_run.CLAUDE_PASTE_WRAPPER
# (that module is heavy to import here); a test asserts both patterns stay identical.
_PASTE_WRAPPER = re.compile(
    r'\s*<pasted_content id="([A-Za-z0-9_-]+)">\r?\n(.*?)\r?\n</pasted_content id="\1">\s*', re.DOTALL)


def _human_prompt_text(rec: dict) -> str | None:
    """Prompt text when rec is a human prompt that opens a turn (shared judgement _user_event), else None."""
    event = _user_event(rec)
    return event[1] if event is not None and event[0] == "prompt" else None


def _record_epoch(rec: dict) -> float | None:
    ts = rec.get("timestamp")
    if not isinstance(ts, str) or not ts:
        return None
    try:
        parsed = dt.datetime.fromisoformat(ts.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.timestamp()


def meeting_turn_hold(records: list[dict], *, now: float, grace: float = MEETING_TURN_GRACE_SECONDS) -> bool:
    """True when the last human prompt is a meeting turn whose turn closed less than `grace` seconds ago.

    An open turn is False (busy() already blocks it); so is a missing mark or a missing timestamp.
    """
    last = None
    for index, rec in enumerate(records):
        if _human_prompt_text(rec) is not None:
            last = index
    if last is None:
        return False
    text = _human_prompt_text(records[last]) or ""
    pasted = _PASTE_WRAPPER.fullmatch(text)
    if MEETING_PROMPT_MARK not in (pasted.group(2) if pasted else text):
        return False
    tail = records[last:]
    if last_turn_open(tail):
        return False
    closer = None
    for rec in tail:
        message = rec.get("message")
        if (rec.get("type") == "assistant" and not rec.get("isSidechain") and not rec.get("isApiErrorMessage")
                and isinstance(message, dict) and message.get("stop_reason") == "end_turn"
                and _text(message.get("content")).strip()):
            closer = rec
    if closer is None:
        return False
    closed_at = _record_epoch(closer)
    if closed_at is None:
        return False
    return now - closed_at < grace


def turn_open(
    transcript: Path | None, *, now: float, screen_idle_since: float | None,
    marker_path: Path = INJECT_MARKER_PATH, ignore_who: str | None = None,
) -> bool:
    if inject_marker_fresh(now=now, path=marker_path, ignore_who=ignore_who):
        return True
    if transcript is None:
        return False
    if screen_idle_since is not None and now - screen_idle_since >= IDLE_CLOSE_SECONDS:
        return False
    transcript = Path(transcript)
    try:
        size = transcript.stat().st_size
    except OSError:
        return False
    if size == 0:
        return False
    window = TAIL_START_BYTES
    while True:
        records = read_tail_records(transcript, window)
        if records:
            return last_turn_open(records)
        if window >= size or window >= TAIL_MAX_BYTES:
            break
        window = min(window * 2, TAIL_MAX_BYTES)
    # Non-empty file but no complete record readable (e.g. one huge line): assume open.
    return True
