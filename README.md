# Telegram Assistant

A small, generic Telegram bot that runs scripts on your server. Drop an
executable in a folder and it becomes a command. Authorised users only.

## How it works

The bot scans `scripts/` on startup and treats every executable file (or symlink to one) as a
command. `scripts/` is gitignored: your deployment (e.g. Ansible) fills it.

The **filename is the command name**. Anything you type after it is passed as arguments, like a
shell. `/help` and `/tunnel@YourBot ssh` work too: one leading `/` and a trailing `@botname` are
ignored. A pasted link runs `url <link>` when a `url` command is installed; any unknown word shows
the help list. Long output is split into several messages.

| You send          | Bot runs                      |
|-------------------|-------------------------------|
| `system disk`     | `scripts/system disk`         |
| `/help`           | the built-in help list        |
| `https://x.y`     | `scripts/url https://x.y`     |

## Modules

Reusable commands live in `modules/<name>/`: one or more executables, plus an optional
`README.md`, `requirements.txt` and `*.example` config. A module is live only when its
executables are in `scripts/` (symlink them, so a `git pull` updates them). No flags, no config.

| Module   | Commands |
|----------|----------|
| `system` | `system` (buttons), `system disk\|mem\|uptime\|logins\|top\|temp\|failed` |
| `url`    | `url <link>` (and pasted links). Needs `modules/url/requirements.txt` |
| `exec`   | `exec <command>` + `PASSWORD:` (email one-time password). See `modules/exec/README.md` |

```bash
ln -s ../modules/system/system scripts/system
```

## Command standard

Every command, in `modules/` or deployed into `scripts/`, follows these rules:

1. Name: one lowercase word per area; actions are arguments (`tunnel rdp 30`).
2. The bare word of a command with actions replies with buttons for them (`#telegram-json`).
3. Every run prints at least one result line, success or failure. Never silent.
   (If a command prints nothing, the bot says `<cmd>: done, no output` — a bug to fix.)
4. Line 2 is `# description: ...` (shown by help).
5. Actions that cut something off (restart a device, shut down a PC) reached via a button ask
   [Confirm]/[Cancel] first; typed in full they run directly.
6. Output must be readable on a phone: short lines, nothing wider than ~40 characters.

Example:
```bash
#!/bin/bash
# description: Ping a host
ping -c 3 "$1" | tail -2
```
`chmod +x`, restart the bot. To expose a root-only tool, add a wrapper that calls it via `sudo`
and allow exactly that command in sudoers.

## Buttons (rich output)

Every script run gets these environment variables:

- `TG_CHAT_ID`: the chat the command came from (always set).
- `TG_TRIGGER`: `text` (typed message) or `button` (an inline button was tapped).
- `TG_MESSAGE_ID`: id of the message whose button was tapped (button trigger only).

If stdout starts with the exact line `#telegram-json`, the rest is one JSON object
(the object may also follow the marker on the same line):

```json
{"text": "Move Mummies (2023)?",
 "buttons": [[{"text": "Yes", "cmd": "tidy yes abc123"}, {"text": "No", "cmd": "tidy close"}]],
 "edit": true, "silent": false}
```

- `text`: the message text.
- `buttons`: optional rows of inline buttons. `cmd` is handled exactly like typed
  text when tapped (same command lookup, same authorisation), with `TG_TRIGGER=button`.
  `cmd` is limited to 64 bytes (UTF-8); longer buttons are dropped with a log warning.
- `edit`: defaults to true for a button tap, which edits the tapped message (text and
  buttons; no buttons removes the keyboard). `false`, or a typed trigger, sends a new message.
- `silent`: true sends nothing (use when a background worker will message or edit by itself).

Malformed JSON is sent as plain text. Output without the marker behaves as before.
A detached worker can put the same buttons in `reply_markup` itself (`inline_keyboard`,
`callback_data` = the `cmd` string) and taps on its messages work too.

Example (`scripts/ask`):

```bash
#!/bin/bash
# description: Example with buttons
cat <<JSON
#telegram-json
{"text": "Trigger was ${TG_TRIGGER}. Pick one:",
 "buttons": [[{"text": "Uptime", "cmd": "uptime"}, {"text": "Disk", "cmd": "df"}]]}
JSON
```

## Setup

1. `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
   (plus each enabled module's `requirements.txt`).
2. Copy `config.py.template` to `config.py`: bot token, authorised user IDs and usernames.
3. Symlink the modules you want into `scripts/`, add your own commands there.
4. `.venv/bin/python telegrambot.py`

## Running tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Sudoers

Commands that need root run via `sudo`. Allow the bot's service user exactly those commands
(e.g. `botuser ALL=(root) NOPASSWD: /usr/local/sbin/tool *`), never `ALL`. Only the `exec`
module needs broad sudo, so enable it only where you accept that.

## License

MIT.
