#!/usr/bin/env python3
"""Static server for the viewer + a tiny write API for the kinematics overlay. Stdlib only.

  python3 serve.py [--port 8080] [--dir viewer]

GET  /...                          static files (index.html, models/*.glb, models/*.json)
POST /api/kinematics/<stem>        body = JSON -> models/<stem>.kinematics.json (atomic write, keeps 5 backups)
"""
import argparse
import json
import os
import re
import shutil
import sys
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

STEM = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")


class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        m = re.match(r"^/api/kinematics/([^/?]+)$", self.path)
        if not m or not STEM.match(m.group(1)):
            return self.send_error(404)
        n = int(self.headers.get("Content-Length", "0"))
        if n > 20_000_000:
            return self.send_error(413)
        try:
            data = json.loads(self.rfile.read(n).decode("utf-8"))
            assert isinstance(data, dict) and "groups" in data and "joints" in data
        except Exception as e:  # noqa
            return self.send_error(400, f"bad JSON: {e}")
        path = os.path.join(self.directory, "models", f"{m.group(1)}.kinematics.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path):
            bdir = os.path.join(self.directory, "models", "_backup")
            os.makedirs(bdir, exist_ok=True)
            shutil.copy(path, os.path.join(bdir, f"{m.group(1)}.kinematics.{time.strftime('%Y%m%d-%H%M%S')}.json"))
            old = sorted(os.listdir(bdir))
            for f in old[:-5]:
                os.remove(os.path.join(bdir, f))
        data["saved"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, sort_keys=True)
        os.replace(tmp, path)
        body = json.dumps({"ok": True, "path": path, "saved": data["saved"]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        if self.path.startswith("/models/") and self.path.endswith(".json"):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        sys.stdout.write("%s - %s\n" % (self.address_string(), fmt % args))
        sys.stdout.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--dir", default=os.path.dirname(os.path.abspath(__file__)))
    a = ap.parse_args()
    handler = lambda *x, **k: Handler(*x, directory=a.dir, **k)  # noqa: E731
    print(f"serving {a.dir} on :{a.port}", flush=True)
    ThreadingHTTPServer(("", a.port), handler).serve_forever()


if __name__ == "__main__":
    main()
