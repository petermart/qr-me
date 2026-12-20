---
name: qr-me
description: Wake the computer screen and show a giant QR code of a link (usually a Claude artifact of the current work) so the user can scan it from across the room or from bed. Use when the user says "QR me", "put a QR code on the screen", "show me a QR of that", or asks to see something on their phone.
---

# QR me

1. Make sure there's something to link to.
   - **Pages you write for this (summaries, open questions, status):** don't use a claude.ai artifact link. The user's iPhone hands claude.ai links to the Claude app, which doesn't open the page. Write a plain HTML file in its own folder and serve it on the home Wi-Fi:
     run `python3 ~/.claude/skills/qr-me/serve.py <folder> --port 8765 --minutes 30` as a background command, then show `http://<LAN IP>:8765/`.
     It binds to the LAN address only. A page can `fetch("/answers", {method: "POST", body: JSON})`: each post is printed and saved to `<folder>/answers.jsonl`, and a body with `"done": true` makes the server exit, so you're woken when the user presses Send.
   - **Style for these pages:** highly readable, never a brand look. Black on white, system font, 18-19px body, big buttons (52px+), one blue accent for selected states. The user asked for this.
   - **Anything already public** (a live site, a Railway app): its https link works as is.
2. Run `~/.claude/skills/qr-me/qrme.py show "<url>" --title "<two to four words>" --minutes 15 [--unlock]`.
   With `--unlock` it unlocks the session so the QR is visible from bed (use it only if the user has said that is OK; leave it off otherwise). It turns the monitors on, keeps the screen awake while the QR is up, and opens a separate full-screen Chrome app window: white page, QR filling most of the height, the title above and the link below. Chrome's update popups are turned off for this window. Esc, a click or the timer closes it.
3. Check it's actually visible: take one screenshot (`~/.claude/skills/hold-my-hand/hmh.py look`) and look. If something covers the QR, fix that and show it again. The PushNotification tool with the link is a backup, but it only reaches the phone when Remote Control is connected.
4. Tell the user in one line, and speak it too if listen or hold-my-hand is running.

`qrme.py close` takes it down early. `qrme.py svg <url> out.svg` writes just the QR image. The library lives in this skill's own `.venv` (`qrcode`).
