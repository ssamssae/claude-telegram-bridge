# Claude Telegram Bridge 0.14.29

**Security fix. Please upgrade.** From 0.12.0 to 0.14.28, the bridge could approve a Claude Code permission prompt, or answer a question, that nobody had answered.

```bash
pipx upgrade claude-telegram-bridge        # or: pip install -U claude-telegram-bridge
systemctl --user restart claude-telegram-bridge                         # Linux or WSL
launchctl kickstart -k gui/$(id -u)/com.user.claude-telegram-bridge     # macOS
```

- What happened: after typing your message into Claude Code, the bridge pressed Enter up to five times in about one second, without looking at the screen. If a permission prompt or a question opened in that second, the extra Enter chose the first option, which is usually "Yes". In our test with Claude Code 2.1.358, a short request to run a command was approved this way every time.
- Who is affected: anyone who runs Claude Code in a mode that asks for permission, or who relies on its questions.
- What changed: the bridge presses Enter only while it can see your message in the input box. If a prompt is open, your message waits in line and goes in after you answer the prompt.
- If you cannot upgrade now: add `CLB_SUBMIT_KEY_REPEAT=1` to the bridge's environment file and restart it. The extra Enters stop.
- If the bridge cannot recognize your input box, it holds the message and tells you. `CLB_SUBMIT_SCREEN_GUARD=0` turns the first check off.

## Known issues

Both were there before this version.

- In a window 80 columns wide, a permission prompt with a long folder name arrives in Telegram as a notice without buttons. Widen the tmux window to about 130 columns, or answer in the terminal.
- A message you send while Claude is working can go in a second time about a minute later. Wait for the answer before you send a request that changes files.

Validation: we ran this version with a real Telegram bot and Claude Code 2.1.358. Seven permission prompts and five questions opened, and none was answered by itself. In a separate run, 25 permission prompts and 17 questions gave the same result. The public test suite passes.

This release is published on GitHub and PyPI. Upgrading changes no service file and needs no new settings.
