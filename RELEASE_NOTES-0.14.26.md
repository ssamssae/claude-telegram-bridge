# Claude Telegram Bridge 0.14.26

This release adds what the new Claude Slack Bridge (`claude-slack-bridge` 0.1.0) needs from this package. It also ships the bridge changes that were held back from the 0.14.25 hotfix.

```bash
pipx upgrade claude-telegram-bridge        # or: pip install -U claude-telegram-bridge
systemctl --user restart claude-telegram-bridge                         # Linux or WSL
launchctl kickstart -k gui/$(id -u)/com.user.claude-telegram-bridge     # macOS
```

- Slack bridge support: the package now ships the `session_turn_state` module. When a second entry point (the Slack bridge) types into the same Claude Code window, each side writes a short "just typed" marker and checks for an open turn before it clears the input line. One side no longer wipes the other side's prompt. Two new settings: `CLB_INJECTOR` (the name written in the marker, default `telegram`) and `CLB_INJECT_MARKER` (the marker file, default `~/.local/state/claude-telegram-bridge/claude-last-inject.json`). If you only use Telegram, nothing changes.
- Fewer progress message edits: the bridge skips an edit that would show the same content, and merges edits to one message with a 15-second delay. After 5 minutes of a turn the delay grows to 30 seconds, and after 20 minutes to 60 seconds. One card stops at 120 progress edits. The flow heartbeat moves from 45 to 60 seconds, and the progress board updates at most every 30 seconds. Set `CLB_EDIT_COALESCE=0` to get the old timing back.
- Telegram rate limits (HTTP 429): the bridge now counts sends per lane without blocking them (`CLB_LANE_BUDGET=count`, the default; `enforce` blocks, `off` stops counting). When Telegram blocks sending for 5 minutes or more, the bridge runs your optional relay alert script once for that block, if you set one up. Set `CLB_FLOOD_ALT_ALERT=0` to turn this off.
- Progress card: a dropped or failed send no longer leaves a 0.5-second retry loop running.
- Usage line: when the rate-limit cache file that the context card reads is less than 10 minutes old and shows 5-hour or 7-day usage at 80% or more, the final answer ends with one short usage line. Without that cache file, nothing is added.

Validation: the full public test suite (65 tests, 1 skipped), the export gates (private value scan, module parity, public vocabulary), a twine check of the built wheel and source archive, and an install check in a fresh virtual environment together with `claude-slack-bridge` 0.1.0, including the shared marker path.

This release is published on GitHub and PyPI. Upgrading changes no service file and needs no new settings.
