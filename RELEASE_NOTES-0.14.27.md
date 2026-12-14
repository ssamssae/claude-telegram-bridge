# Claude Telegram Bridge 0.14.27

Small fix release for approval cards that come with "approve / hold" buttons.

```bash
pipx upgrade claude-telegram-bridge        # or: pip install -U claude-telegram-bridge
systemctl --user restart claude-telegram-bridge                         # Linux or WSL
launchctl kickstart -k gui/$(id -u)/com.user.claude-telegram-bridge     # macOS
```

- Approval card close: after you press a button, the bridge now always edits the card to show the result and removes the buttons. Before, the outbound filter could drop that edit, so the buttons stayed and the card looked like it did not respond.
- Already-decided card: if the request was already decided somewhere else (for example a second chat or a second device), pressing a button on the old card now closes it with the recorded result and time. It does not run the request a second time.

If you do not use approval cards with buttons, nothing changes.

Validation: the public test suite, the export gates (private value scan, module parity, public vocabulary), a twine check of the built wheel and source archive, and an install check in a fresh virtual environment.

This release is published on GitHub and PyPI. Upgrading changes no service file and needs no new settings.
