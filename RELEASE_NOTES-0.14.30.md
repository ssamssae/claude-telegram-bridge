# Claude Telegram Bridge 0.14.30

Fixes the two known issues listed in 0.14.29. If you run 0.14.28 or older, please upgrade: [0.14.29](https://github.com/ssamssae/claude-telegram-bridge/releases/tag/v0.14.29) was a security fix, and this version includes it.

```bash
pipx upgrade claude-telegram-bridge        # or: pip install -U claude-telegram-bridge
systemctl --user restart claude-telegram-bridge                         # Linux or WSL
launchctl kickstart -k gui/$(id -u)/com.user.claude-telegram-bridge     # macOS
```

- **A message sent while Claude is working goes in once.** When Claude Code took the message into the turn it was already running, the bridge missed it and sent the same message again about a minute later. A request that changes files could run twice.
- If the bridge cannot tell whether a message reached the session, it no longer sends it again. It tells you, so you can decide.
- **Permission buttons arrive from an 80-column window.** A long option wraps to a second line there, and the bridge could not read it. It now joins the wrapped lines.
- The "don't ask again" button names the folder. With the Korean display, it also says whether the choice lasts for this session or for the project.

## Known issues

- In a window narrower than about 66 columns, a permission prompt can still arrive as a notice without buttons. Widen the tmux window, or answer in the terminal.
- A long folder name that wraps in the middle of a word can show one extra space in the card. The choice itself is not affected.

Validation: we ran this version with a real Telegram bot and Claude Code 2.1.358 in an 80x24 window. Three messages sent during a running turn each went in once and were answered once. Three permission cards arrived with buttons, and allow, deny and "don't ask again" worked. None of the five permission prompts was answered by itself. Sending a photo was checked only with a simulated Telegram server. The public test suite passes.

This release is published on GitHub and PyPI. Upgrading changes no service file and needs no new settings.
