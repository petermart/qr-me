# qr-me

A [Claude Code](https://claude.com/claude-code) skill. Say **"QR me"** and Claude wakes your monitor and puts a giant QR code of its current work on the screen, so you can open it on your phone from across the room or from bed.

- `qrme.py show URL --title "..." --minutes 15 [--unlock]`: full-screen QR in its own Chrome app window. It keeps the screen awake while it's up. `--unlock` also unlocks the session; only use it if you're happy with that.
- `serve.py FOLDER --port 8765`: serves a page on your home Wi-Fi. A page can POST answers back to `/answers`, and Claude gets them, so you can answer Claude's questions by tapping on your phone.
- `qrme.py close` takes it down. `qrme.py svg URL out.svg` writes just the QR.

## Platforms

| | Linux | macOS | Windows |
|---|---|---|---|
| Status | tested daily (KDE Plasma) | supported | best effort, untested |
| Wake + keep awake | `kscreen-doctor`, ScreenSaver D-Bus | `caffeinate` | `SetThreadExecutionState` |
| `--unlock` | `loginctl unlock-session` | not possible (OS security) | not possible (OS security) |

Needs Chrome, Chromium, Edge or Brave for the full-screen window. Without one, the QR opens in your default browser instead.

## Install

```bash
git clone https://github.com/petermart/qr-me ~/.claude/skills/qr-me
python3 -m venv ~/.claude/skills/qr-me/.venv
~/.claude/skills/qr-me/.venv/bin/pip install -r ~/.claude/skills/qr-me/requirements.txt
```
