#!/usr/bin/env python3
"""QR me: wake the screen and show one link as a giant QR code, so it can be scanned from across the room.

    qrme.py show URL [--title TEXT] [--minutes N] [--unlock]
                                                    wake the display (unlock it too with --unlock), keep it awake,
                                                    and show the QR full screen (default 10 min)
    qrme.py close                                   take it down now
    qrme.py svg URL OUT.svg                         just write the QR as an SVG file

The window is a separate Chrome app instance (own profile in $XDG_RUNTIME_DIR/qr-me), so closing it never touches
the user's normal browser. Esc or a click also closes it.
"""
import html, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
VENV_PY = os.path.join(HERE, ".venv", "bin", "python")
if os.path.realpath(sys.executable) != os.path.realpath(VENV_PY) and os.path.exists(VENV_PY):
    os.execv(VENV_PY, [VENV_PY, os.path.abspath(__file__)] + sys.argv[1:])

STATE = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or f"/tmp/qr-me-{os.getuid()}", "qr-me")
PROFILE = os.path.join(STATE, "chrome-profile")


def qr_svg(url):
    import qrcode, qrcode.image.svg
    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, border=2,
                      error_correction=qrcode.constants.ERROR_CORRECT_H)
    return img.to_string(encoding="unicode")


def wake_screen():
    """Turn monitors on and poke the idle timer (KDE Plasma / Wayland). A locked screen stays locked."""
    for cmd in (["kscreen-doctor", "--dpms", "on"],
                ["busctl", "--user", "call", "org.freedesktop.ScreenSaver", "/ScreenSaver",
                 "org.freedesktop.ScreenSaver", "SimulateUserActivity"]):
        try:
            subprocess.run(cmd, timeout=10, capture_output=True)
        except Exception:
            pass


def close():
    subprocess.run(["pkill", "-f", "--", f"--user-data-dir={PROFILE}"], capture_output=True)


def show(url, title="", minutes=10, unlock=False):
    os.makedirs(STATE, exist_ok=True)
    if unlock:                                 # only with the user's say-so (see SKILL.md)
        subprocess.run(["loginctl", "unlock-session"], capture_output=True, timeout=10)
    svg = qr_svg(url)
    short = url.replace("https://", "")
    page = os.path.join(STATE, "qr.html")
    open(page, "w").write(f"""<!doctype html><html><head><meta charset="utf-8"><title>QR me</title>
<style>
html,body{{margin:0;height:100%;background:#fff;color:#111;font:500 2.2vh/1.3 system-ui,sans-serif;cursor:none}}
main{{height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2.5vh}}
.qr{{width:min(82vh,92vw);height:min(82vh,92vw)}} .qr svg{{width:100%;height:100%;display:block}}
h1{{margin:0;font-size:4vh;font-weight:700}} p{{margin:0;color:#555;word-break:break-all;text-align:center;max-width:90vw}}
</style></head><body><main>
{f"<h1>{html.escape(title)}</h1>" if title else ""}
<div class="qr">{svg}</div>
<p>{html.escape(short)} &nbsp;·&nbsp; Esc or click to close</p>
</main><script>
addEventListener('keydown',e=>{{if(e.key==='Escape')close()}});addEventListener('click',()=>close());
setTimeout(()=>close(),{int(minutes * 60000)});
</script></body></html>""")
    close()                                    # one QR window at a time
    shutil.rmtree(PROFILE, ignore_errors=True)
    wake_screen()
    subprocess.Popen(["google-chrome", f"--user-data-dir={PROFILE}", "--no-first-run", "--no-default-browser-check",
                      "--disable-features=Translate,OutdatedBuildDetector", "--check-for-update-interval=31536000",
                      "--disable-background-networking", "--disable-component-update", "--hide-crash-restore-bubble", f"--app=file://{page}", "--start-fullscreen", "--kiosk"],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)
    # auto-close from outside too, in case the page's own timer can't close an app window
    keep = ("busctl --user call org.freedesktop.ScreenSaver /ScreenSaver org.freedesktop.ScreenSaver "
            "SimulateUserActivity >/dev/null 2>&1")
    subprocess.Popen(["bash", "-c", f"end=$((SECONDS+{int(minutes * 60)})); sleep 3; "
                      f"while [ $SECONDS -lt $end ] && pgrep -f -- '--user-data-dir={PROFILE}' >/dev/null; do {keep}; sleep 30; done; "
                      f"pkill -f -- '--user-data-dir={PROFILE}'"],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)
    print(f"showing QR for {url} full screen for {minutes} min (qrme.py close to take it down)")


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return
    if a[0] == "close":
        close(); print("closed"); return
    if a[0] == "svg" and len(a) >= 3:
        open(a[2], "w").write(qr_svg(a[1])); print(a[2]); return
    if a[0] == "show" and len(a) >= 2:
        title = a[a.index("--title") + 1] if "--title" in a else ""
        minutes = float(a[a.index("--minutes") + 1]) if "--minutes" in a else 10
        show(a[1], title, minutes, unlock="--unlock" in a); return
    print(__doc__)


if __name__ == "__main__":
    main()
