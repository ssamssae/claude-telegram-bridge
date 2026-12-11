# Claude Telegram Bridge 0.14.25

**Update notice:** Claude Code 2.1.341 changed the screen it shows for questions (AskUserQuestion). Bridge 0.14.24 and older cannot read that screen, so question and approval cards stop reaching Telegram. Please update to this version and restart the bridge:

```bash
pipx upgrade claude-telegram-bridge        # or: pip install -U claude-telegram-bridge
systemctl --user restart claude-telegram-bridge                         # Linux or WSL
launchctl kickstart -k gui/$(id -u)/com.user.claude-telegram-bridge     # macOS
```

- The bridge reads the Claude Code 2.1.341 question screen again: the "Ask · header" title line, the "Type something else" choice, the lowercase "↑/↓ to navigate · enter to select · esc to cancel" hint (also when a narrow terminal shortens or wraps it), multi-question tabs and the final "Submit answers" step. Question and approval cards reach Telegram again. Question screens from older Claude Code versions still work.
- Multi-select questions: in 2.1.341 a single multi-select question has no review screen. When you press "Done" on the card, the bridge moves the cursor to "Submit", reads the screen again, and presses Enter once only when it still shows the same question with the same checked options and the cursor on "Submit".
- If Claude Code has a question open but the bridge cannot read its screen for 25 seconds, the bridge now sends one short note (without the question text) asking you to answer in the terminal, instead of staying silent.

If you are upgrading from 0.14.23 (the previous PyPI version), this release also includes the 0.14.24 changes. The 0.14.24 SessionStart hook change takes effect after you run `claude-telegram-bridge setup` again, which rewrites the installed hook copy.

Validation: unit tests for the new question screen in the maintainer's bridge suite (they fail on 0.14.24 and pass on this version), the existing question card tests, the full public test suite, and an install check of the built wheel.

This release is published on GitHub and PyPI. Upgrading changes no service file and needs no new settings.
