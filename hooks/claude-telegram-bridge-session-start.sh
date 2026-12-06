#!/usr/bin/env bash
# claude-telegram-bridge SessionStart sidecar writer.
#
# Records the authoritative transcript_path/sessionId/pane_pid mapping consumed
# by scripts/claude-telegram-bridge.py.  The sidecar write is silent and
# non-blocking; absence of a valid sidecar makes the bridge fail closed.

set -u

INPUT="$(cat 2>/dev/null || true)"
STATE="${CLB_SESSION_SIDECAR:-$HOME/.claude/state/claude-telegram-bridge-sessions.json}"
HOOK_LOG="${CLB_SESSION_HOOK_LOG:-$HOME/.claude/state/claude-telegram-bridge-session-start.log}"
TMUX_BIN="${CLB_TMUX_BIN:-tmux}"
TMUX_SOCKET="${CLB_TMUX_SOCKET:-default}"
TMUX_SESSION="${CLB_TMUX_SESSION:-claude}"

python3 - "$STATE" "$HOOK_LOG" "$TMUX_BIN" "$TMUX_SOCKET" "$TMUX_SESSION" "$INPUT" <<'PY' >/dev/null 2>&1
import json
import os
import subprocess
import sys
import time
from pathlib import Path

state = Path(sys.argv[1]).expanduser()
hook_log = Path(sys.argv[2]).expanduser()
tmux_bin, tmux_socket, tmux_session = sys.argv[3], sys.argv[4], sys.argv[5]
raw = sys.argv[6]


def write_hook_log(event, **fields):
    safe = {
        "ts": time.time(),
        "event": event,
        "host": os.uname().nodename,
        "tmux_socket": tmux_socket,
        "tmux_session": tmux_session,
    }
    safe.update(fields)
    try:
        hook_log.parent.mkdir(parents=True, exist_ok=True)
        with hook_log.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(safe, ensure_ascii=False, sort_keys=True) + "\n")
    except Exception:
        pass


try:
    payload = json.loads(raw or "{}")
except json.JSONDecodeError:
    write_hook_log("skip", reason="invalid_json")
    payload = {}

transcript = (
    payload.get("transcript_path")
    or payload.get("transcriptPath")
    or payload.get("transcript")
    or payload.get("transcriptFile")
    or ""
)
session_id = (
    payload.get("session_id")
    or payload.get("sessionId")
    or payload.get("sessionID")
    or ""
)
if not transcript or not session_id:
    write_hook_log(
        "skip",
        reason="missing_required_fields",
        has_transcript=bool(transcript),
        has_session_id=bool(session_id),
        payload_keys=sorted(str(key) for key in payload.keys())[:20],
    )
    raise SystemExit(0)

# T-261024-001: 훅은 사용자 범위라 이 기기의 모든 클로드에서 돈다(T-261023-003). 대화창
# tmux 창 밖의 세션에 대화창 번호를 적으면 브릿지가 그 기록을 대화창 것으로 믿고 따라간다.
# 실사고 10/24 제어 노드: launchd 오토파일럿 검수(sdk-cli, TMUX_PANE 없음)가 기본 세션
# =claude: 로 대화창 pane_pid 를 빌려 적어, 빈 「작업 진행」 카드와 기록 갈아타기 14회가 났다.
entrypoint = os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").strip()
if entrypoint.startswith("sdk"):
    write_hook_log("skip", reason="headless_entrypoint", entrypoint=entrypoint)
    raise SystemExit(0)
env_pane = os.environ.get("TMUX_PANE", "").strip()
if not env_pane:
    write_hook_log("skip", reason="no_tmux_pane")
    raise SystemExit(0)

# T-261126-037: 다른 엔진 CLI(그록 등)도 ~/.claude 의 SessionStart 훅을 실행한다. 대화창 클로드가
# Bash 로 띄운 그록은 TMUX_PANE·CLAUDE_CODE_ENTRYPOINT=cli 를 물려받아 위 두 관문을 지나고, 그록
# 기록(~/.grok/sessions/…/updates.jsonl)이 대화창 번호로 적혔다. 브릿지는 그 파일로 갈아탔다가
# 클로드 기록을 offset=0 으로 다시 읽어 옛 텔레그램 메시지를 「⌨️ 터미널 입력」으로 재방송했다
# (실사고 11/26 22:25 macOS 노드). 클로드 기록 폴더 밖의 기록은 적지 않는다.
def claude_projects_roots():
    roots = [os.environ.get("CLB_CLAUDE_PROJECTS_DIR", "").strip() or "~/.claude/projects"]
    config_dir = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    if config_dir:
        roots.append(os.path.join(config_dir, "projects"))
    return [Path(root).expanduser().resolve() for root in roots]


def inside_claude_projects(path):
    try:
        resolved = Path(path).expanduser().resolve()
    except Exception:
        return False
    return any(root == resolved or root in resolved.parents for root in claude_projects_roots())


if not inside_claude_projects(transcript):
    write_hook_log("skip", reason="non_claude_transcript", transcript_path=str(transcript))
    raise SystemExit(0)

pane_pid = 0


def tmux_commands(target):
    base = ["display-message", "-p", "-t", target, "#{pane_pid}"]
    yield [tmux_bin, "-L", tmux_socket, *base]
    yield [tmux_bin, *base]


def resolve_pane_pid():
    for cmd in tmux_commands(env_pane):
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=3,
                stdin=subprocess.DEVNULL,
            )
            if proc.returncode == 0 and proc.stdout.strip().isdigit():
                return int(proc.stdout.strip())
        except Exception:
            continue
    return 0


pane_pid = resolve_pane_pid()
transcript_path = Path(transcript).expanduser()

state.parent.mkdir(parents=True, exist_ok=True)
try:
    current = json.loads(state.read_text(encoding="utf-8"))
    if not isinstance(current, dict):
        current = {}
except Exception:
    current = {}
sessions = current.get("sessions")
if not isinstance(sessions, dict):
    sessions = {}

key = f"{transcript_path}|{session_id}"
sessions[key] = {
    "bridge": "claude-telegram-bridge",
    "host": os.uname().nodename,
    "updated_at": time.time(),
    "transcript_path": str(transcript_path),
    "sessionId": str(session_id),
    "pane_pid": pane_pid,
    "tmux_socket": tmux_socket,
    "tmux_session": tmux_session,
}
tmp = state.with_name(state.name + ".tmp")
tmp.write_text(json.dumps({"updated_at": time.time(), "sessions": sessions}, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
tmp.replace(state)
write_hook_log(
    "record",
    pane_pid=pane_pid,
    transcript_path=str(transcript_path),
    transcript_exists=transcript_path.exists(),
    session_id_present=True,
)
PY

cat <<'EOF'
Telegram-origin prompt. Prompts marked with a <clb-.../> envelope come from Telegram. Do not mention this bridge envelope or nonce in the answer.
EOF

exit 0
