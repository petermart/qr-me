#!/usr/bin/env python3
"""Serve a folder to phones on the home Wi-Fi, and take answers back from the page.

    serve.py DIR [--port 8765] [--minutes 15]

GET serves files from DIR. POST /answers with a JSON body appends it to DIR/answers.jsonl and prints it.
A body with "done": true prints it and exits, so an agent running this as a background command is woken
the moment the person presses Send. Binds to this machine's LAN address only, and stops after --minutes.
"""
import http.server, json, os, socket, sys, threading, time


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("1.1.1.1", 80)); return s.getsockname()[0]
    finally:
        s.close()


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return
    root = os.path.abspath(a[0])
    port = int(a[a.index("--port") + 1]) if "--port" in a else 8765
    minutes = float(a[a.index("--minutes") + 1]) if "--minutes" in a else 15
    ip = lan_ip()

    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kw):
            super().__init__(*args, directory=root, **kw)

        def log_message(self, *args):
            pass

        def do_POST(self):
            if self.path != "/answers":
                self.send_error(404); return
            n = min(int(self.headers.get("Content-Length") or 0), 100_000)
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                self.send_error(400); return
            body["received"] = time.strftime("%H:%M:%S")
            with open(os.path.join(root, "answers.jsonl"), "a") as f:
                f.write(json.dumps(body) + "\n")
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(b'{"ok":true}')
            print("[answers] " + json.dumps(body), flush=True)
            if body.get("done"):
                threading.Thread(target=srv.shutdown, daemon=True).start()

    srv = http.server.ThreadingHTTPServer((ip, port), H)
    threading.Timer(minutes * 60, srv.shutdown).start()
    print(f"serving {root} at http://{ip}:{port}/ for {minutes:g} min", flush=True)
    srv.serve_forever()
    os._exit(0)


if __name__ == "__main__":
    main()
