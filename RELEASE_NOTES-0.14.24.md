# Claude Telegram Bridge 0.14.24

- The first terminal input of a new Claude Code session now reaches your phone as a "⌨️ terminal input" card. Before, when the bridge waited for the new session's transcript file and found it later, it started reading at the end of the file and skipped that first input. A transcript file that appears while the bridge is waiting for it is now read from shortly before it appeared (bounded by time and size), so restarts still do not resend old history.
- When Telegram answers with 429 (too many requests), the bridge now keeps one shared cooldown for that bot and chat instead of sleeping and retrying each call. During the cooldown it skips message edits, typing indicators and decorative messages, and it holds normal messages (final replies, cards, receipts) in its outbox. After the cooldown ends it sends the held messages one at a time.
- A message you send while Claude is working, and that Claude Code takes into the running turn, no longer becomes the owner of the next turn. Replies stop shifting by one and landing under the wrong message.
- When you press "Send" on a feedback card while the terminal is busy, the card now says the bridge will send it at the next idle moment and keeps only a "Cancel" button. The bridge sends it once when the input line is idle and never types into another dialog, another draft or text you are writing.
- Korean approval cards read the full approval text, not only the six lines shown on the card, to find who asks and to explain the request. The newer `rm` warning ("can't rule out a dangerous removal") gets a Korean explanation, and the model and effort switch dialogs are labeled as settings confirmations instead of permission requests.
- Progress cards no longer read a fraction whose first number is larger than the second, such as a version number in a file path, as progress. The percentage is always kept between 0 and 100.
- Question cards now recover when Claude Code draws an "↑ N more lines" scroll marker above the question hints in fullscreen mode. Before, the bridge could not read the question and sent only a "check the screen" note.
- The SessionStart hook no longer records transcripts that live outside Claude Code's own projects folder (for example from another coding tool) in the bridge's session list, so the bridge does not bind to them.

Validation: each change is covered by unit tests in the maintainer's bridge suite; the full public test suite; and an install check of the built wheel.

This release is published on GitHub only. Upgrading changes no service file and needs no new settings. The installed SessionStart hook is a copy, so the hook change above takes effect after you run `claude-telegram-bridge setup` again, which rewrites that copy.
