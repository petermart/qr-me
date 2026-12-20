#!/usr/bin/env python3
"""QR me: wake the screen and show one link as a giant QR code, so it can be scanned from across the room.

    qrme.py show URL [--title TEXT] [--minutes N] [--unlock]
                                                    wake the display (unlock it too with --unlock), keep it awake,
                                                    and show the QR full screen (default 10 min)
    qrme.py close                                   take it down now
    qrme.py svg URL OUT.svg                         just write the QR as an SVG file

The window is a separate Chrome app instance (its own profile in a private temp folder), so closing it never
touches the user's normal browser. Esc or a click also closes it.

Linux (KDE/Plasma) is the tested platform; macOS is supported; Windows is best-effort and untested.
Without Chrome/Chromium it opens the QR in the default browser instead (not full screen, closes by hand).
"""
import getpass, html, os, pathlib, shutil, signal, subprocess, sys, tempfile, time

MAC = sys.platform == "darwin"
WIN = os.name == "nt"
LINUX = not MAC and not WIN

HERE = os.path.dirname(os.path.abspath(__file__))
VENV_PY = os.path.join(HERE, ".venv", "Scripts", "python.exe") if WIN else os.path.join(HERE, ".venv", "bin", "python")
if os.path.realpath(sys.executable) != os.path.realpath(VENV_PY) and os.path.exists(VENV_PY):
    os.execv(VENV_PY, [VENV_PY, os.path.abspath(__file__)] + sys.argv[1:])

STATE = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or os.path.join(tempfile.gettempdir(), f"qr-me-{getpass.getuser()}"),
                     "qr-me")
PROFILE = os.path.join(STATE, "chrome-profile")
PIDFILE = os.path.join(STATE, "chrome.pid")
DETACH = ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | getattr(subprocess, "DETACHED_PROCESS", 0)} if WIN
          else {"start_new_session": True})


def find_chrome():
    """Path to Chrome or Chromium, or None."""
    if MAC:
        for app in ("Google Chrome", "Chromium", "Microsoft Edge", "Brave Browser"):
            p = f"/Applications/{app}.app/Contents/MacOS/{app}"
            if os.path.exists(p):
                return p
        return None
    if WIN:
        for base in (os.environ.get("PROGRAMFILES", ""), os.environ.get("PROGRAMFILES(X86)", ""), os.environ.get("LOCALAPPDATA", "")):
            for rel in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe"):
                p = os.path.join(base, rel)
                if base and os.path.exists(p):
                    return p
        return shutil.which("chrome") or shutil.which("msedge")
    return next((shutil.which(c) for c in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser")
                 if shutil.which(c)), None)


def qr_svg(url):
    import qrcode, qrcode.image.svg
    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, border=2,
                      error_correction=qrcode.constants.ERROR_CORRECT_H)
    return img.to_string(encoding="unicode")


def wake_screen():
    """Turn monitors on and poke the idle timer. A locked screen stays locked."""
    if LINUX:     # KDE Plasma / Wayland, and any desktop with the freedesktop ScreenSaver API
        cmds = (["kscreen-doctor", "--dpms", "on"],
                ["busctl", "--user", "call", "org.freedesktop.ScreenSaver", "/ScreenSaver",
                 "org.freedesktop.ScreenSaver", "SimulateUserActivity"])
    elif MAC:     # -u declares the user active, which wakes the display
        cmds = (["caffeinate", "-u", "-t", "2"],)
    else:
        _win_keep_awake(); return
    for cmd in cmds:
        try:
            subprocess.run(cmd, timeout=10, capture_output=True)
        except Exception:
            pass


def _win_keep_awake():
    try:
        import ctypes   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001 | 0x00000002)
    except Exception:
        pass


def unlock_session():
    """Linux only (loginctl). macOS and Windows don't let a program unlock the screen, by design."""
    if LINUX:
        subprocess.run(["loginctl", "unlock-session"], capture_output=True, timeout=10)
    else:
        print("note: can't unlock the screen on this OS; the QR shows once you unlock it")


def _alive(pid):
    if WIN:
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
        return str(pid) in out
    try:
        os.kill(pid, 0); return True
    except OSError:
        return False


def close():
    try:
        pid = int(open(PIDFILE).read())
        if WIN:
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        else:
            os.kill(pid, signal.SIGTERM)
    except Exception:
        pass
    if not WIN:   # also catch helper processes and windows from older versions
        subprocess.run(["pkill", "-f", "--", f"--user-data-dir={PROFILE}"], capture_output=True)
    try:
        os.remove(PIDFILE)
    except OSError:
        pass


def watch(pid, minutes):
    """Runs detached: keep the screen awake while the QR window is open, close it when time is up."""
    end = time.time() + minutes * 60
    time.sleep(3)
    while time.time() < end and _alive(pid):
        wake_screen()
        time.sleep(max(1, min(30, end - time.time())))
    close()


def show(url, title="", minutes=10, unlock=False):
    os.makedirs(STATE, exist_ok=True)
    if unlock:                                 # only with the user's say-so (see SKILL.md)
        unlock_session()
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
    chrome = find_chrome()
    if not chrome:
        import webbrowser
        webbrowser.open(pathlib.Path(page).as_uri())
        print(f"no Chrome found: opened the QR in your default browser (close it by hand)"); return
    p = subprocess.Popen([chrome, f"--user-data-dir={PROFILE}", "--no-first-run", "--no-default-browser-check",
                          "--disable-features=Translate,OutdatedBuildDetector", "--check-for-update-interval=31536000",
                          "--disable-background-networking", "--disable-component-update", "--hide-crash-restore-bubble",
                          f"--app={pathlib.Path(page).as_uri()}", "--start-fullscreen", "--kiosk"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **DETACH)
    open(PIDFILE, "w").write(str(p.pid))
    # keep the screen awake while it's up, and close it from outside when time is up
    subprocess.Popen([sys.executable, os.path.abspath(__file__), "_watch", str(p.pid), str(minutes)],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **DETACH)
    print(f"showing QR for {url} full screen for {minutes} min (qrme.py close to take it down)")


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return
    if a[0] == "_watch" and len(a) >= 3:
        watch(int(a[1]), float(a[2])); return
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
