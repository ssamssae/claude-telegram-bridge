# Claude Telegram Bridge 0.14.28

Link previews are now off in every message the bridge sends. Telegram no longer opens a link in an answer on its own. Links still work.

```bash
pipx upgrade claude-telegram-bridge        # or: pip install -U claude-telegram-bridge
systemctl --user restart claude-telegram-bridge                         # Linux or WSL
launchctl kickstart -k gui/$(id -u)/com.user.claude-telegram-bridge     # macOS
```

- Why: Telegram opens a link in a message to build the preview, even if nobody taps it. If a page or file the AI reads hides an instruction, it could make the AI put a secret into a link in its answer, and that request alone could leak it.
- The option goes on every new message and every edit, also when the bridge sends again after a failure. The preview card under a message is gone. Photos and files look the same.

Validation: the public test suite with four new tests, which check the request that leaves the bridge, and a mutation probe that removes the option and sees those tests fail.

This release is published on GitHub and PyPI. Upgrading changes no service file and needs no new settings.
