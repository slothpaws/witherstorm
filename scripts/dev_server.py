"""Live model viewer: like Vite, but for the Witherstorm model.

Run:  python3 -u scripts/dev_server.py   (or: just dev)
Open: http://localhost:5173

What it does:
  1. Serves the 3D viewer page (scripts/viewer/).
  2. Watches scripts/model/*.py. When you save one, it runs generate.py.
  3. Watches the generated model + textures. When they change, it tells every open
     viewer page to reload them (using "server-sent events", a simple one-way push).
The game's dev client watches the same generated files, so it updates too.
"""
import json
import os
import queue
import subprocess
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
VIEWER = os.path.join(ROOT, "scripts", "viewer")
MODEL_SRC = os.path.join(ROOT, "scripts", "model")
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "witherstorm")
REFS = os.path.join(ROOT, ".scratch")
PORT = int(os.environ.get("PORT", "5173"))

clients = []            # one queue per open viewer page
clients_lock = threading.Lock()
last_error = None


def broadcast(event, data=""):
    with clients_lock:
        for q in clients:
            q.put((event, data))


def mtimes(folder, exts):
    out = {}
    for dirpath, _, files in os.walk(folder):
        for f in files:
            if f.endswith(exts):
                p = os.path.join(dirpath, f)
                try:
                    out[p] = os.stat(p).st_mtime_ns
                except FileNotFoundError:
                    pass
    return out


def regenerate():
    global last_error
    t = time.time()
    r = subprocess.run([sys.executable, os.path.join(MODEL_SRC, "generate.py")], capture_output=True, text=True)
    if r.returncode == 0:
        last_error = None
        print(f"[gen] {r.stdout.strip()} ({(time.time() - t) * 1000:.0f} ms)")
        broadcast("ok")
    else:
        last_error = r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "generate.py failed"
        print(f"[gen] ERROR\n{r.stderr}")
        broadcast("error", r.stderr.strip())


def watch():
    src = mtimes(MODEL_SRC, (".py",))
    out = mtimes(ASSETS, (".json", ".png"))
    while True:
        time.sleep(0.25)
        now_src = mtimes(MODEL_SRC, (".py",))
        if now_src != src:
            src = now_src
            regenerate()
        now_out = mtimes(ASSETS, (".json", ".png"))
        if now_out != out:
            out = now_out
            print("[watch] model files changed -> reloading viewers")
            broadcast("reload")


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # keep the terminal quiet

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def translate_path(self, path):
        path = path.split("?", 1)[0]
        for prefix, folder in (("/assets/", ASSETS), ("/ref/", REFS)):
            if path.startswith(prefix):
                return os.path.join(folder, path[len(prefix):])
        return os.path.join(VIEWER, path.lstrip("/") or "index.html")

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/events":
            return self.events()
        if path == "/refs":
            names = sorted(f for f in os.listdir(REFS) if f.lower().endswith((".png", ".jpg", ".jpeg"))) \
                if os.path.isdir(REFS) else []
            body = json.dumps(names).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def events(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        q = queue.Queue()
        with clients_lock:
            clients.append(q)
        try:
            if last_error:
                q.put(("error", last_error))
            while True:
                try:
                    event, data = q.get(timeout=15)
                    msg = f"event: {event}\n" + "".join(f"data: {line}\n" for line in (data or "-").splitlines()) + "\n"
                except queue.Empty:
                    msg = ": ping\n\n"  # keeps the connection open
                self.wfile.write(msg.encode())
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            with clients_lock:
                clients.remove(q)


def main():
    regenerate()
    threading.Thread(target=watch, daemon=True).start()
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    server.daemon_threads = True
    print(f"Witherstorm viewer: http://localhost:{PORT}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
