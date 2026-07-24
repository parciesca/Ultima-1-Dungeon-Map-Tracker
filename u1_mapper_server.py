#!/usr/bin/env python3
"""
U1 Dungeon Mapper - tiny local server.

Serves the mapper app and reads/writes real .u1map.json files that live in this
folder, so your dungeons genuinely live on disk instead of in browser storage.

Layout it expects (this file sits in the "maps" folder):

    maps/
      u1_mapper_server.py      <- this file
      u1-dungeon-mapper.html   <- the app
      Par/                     <- a "save" (one U1 playthrough)
        the-dungeon-of-doubt.u1map.json
      <other saves>/...

A "save" is just a subfolder of maps/. Its dungeons are the *.u1map.json files
inside it. Nothing here talks to the internet; it binds to 127.0.0.1 only.

Run it by double-clicking "Start U1 Mapper.bat", or:  py u1_mapper_server.py
Stop it with Ctrl+C or by closing the window.
"""

import json
import os
import re
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent            # the maps/ folder
APP = ROOT / "u1-dungeon-mapper.html"

# A save-folder name: letters/digits/space and a few safe punctuation marks.
SAVE_RE = re.compile(r"^[A-Za-z0-9 _.\-]{1,64}$")
# A dungeon filename we are willing to touch.
FILE_RE = re.compile(r"^[A-Za-z0-9 _\-]{1,80}\.u1map\.json$")
MAX_BODY = 8 * 1024 * 1024                         # 8 MB is plenty for a dungeon


def is_hidden(name: str) -> bool:
    """Subfolders starting with . or _ are tool/archive space, not saves."""
    return name.startswith(".") or name.startswith("_")


def slugify(name: str) -> str:
    s = re.sub(r"[^\w\s-]", "", (name or "").strip()).lower()
    s = re.sub(r"[\s_]+", "-", s).strip("-")
    return s or "dungeon"


def save_dir(name: str):
    """Resolve a save name to a directory strictly inside ROOT, or None."""
    if not name or not SAVE_RE.match(name) or is_hidden(name):
        return None
    p = (ROOT / name).resolve()
    if p.parent != ROOT or not p.is_dir():
        return None
    return p


def list_saves():
    out = []
    for p in sorted(ROOT.iterdir(), key=lambda x: x.name.lower()):
        if p.is_dir() and not is_hidden(p.name):
            out.append({"name": p.name, "dungeons": len(list(p.glob("*.u1map.json")))})
    return out


def read_dungeons(name: str):
    d = save_dir(name)
    if d is None:
        return None
    items = []
    for f in sorted(d.glob("*.u1map.json"), key=lambda x: x.name.lower()):
        try:
            items.append({"file": f.name, "payload": json.loads(f.read_text("utf-8"))})
        except Exception as e:  # a corrupt/hand-edited file shouldn't kill the list
            items.append({"file": f.name, "error": str(e)})
    return items


def unique_filename(d: Path, slug: str, keep: str | None):
    """<slug>.u1map.json, bumping -2, -3... to avoid clobbering a *different* file."""
    base = f"{slug}.u1map.json"
    if not (d / base).exists() or base == keep:
        return base
    i = 2
    while True:
        cand = f"{slug}-{i}.u1map.json"
        if not (d / cand).exists() or cand == keep:
            return cand
        i += 1


class Handler(BaseHTTPRequestHandler):
    server_version = "U1Mapper/1.0"

    # ---- small helpers ---------------------------------------------------
    def _send(self, code, body=b"", ctype="application/octet-stream"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj).encode("utf-8"), "application/json; charset=utf-8")

    def _err(self, code, msg):
        self._json({"error": msg}, code)

    def _read_body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > MAX_BODY:
            return None
        return json.loads(self.rfile.read(n).decode("utf-8"))

    def _parts(self):
        path = unquote(self.path.split("?", 1)[0])
        return [seg for seg in path.split("/") if seg], path

    def log_message(self, *a):  # keep the console quiet
        pass

    # ---- routes ----------------------------------------------------------
    def do_GET(self):
        parts, path = self._parts()

        if path in ("/", "/index.html"):
            if not APP.exists():
                return self._err(500, f"App file missing: {APP.name}")
            return self._send(200, APP.read_bytes(), "text/html; charset=utf-8")

        if parts == ["api", "saves"]:
            return self._json({"saves": list_saves(), "root": ROOT.name})

        # /api/saves/<name>/dungeons
        if len(parts) == 4 and parts[:2] == ["api", "saves"] and parts[3] == "dungeons":
            items = read_dungeons(parts[2])
            if items is None:
                return self._err(404, "No such save")
            return self._json({"save": parts[2], "dungeons": items})

        return self._err(404, "Not found")

    do_HEAD = do_GET

    def do_POST(self):
        parts, _ = self._parts()
        # Create a new save (subfolder).
        if parts == ["api", "saves"]:
            body = self._read_body() or {}
            name = (body.get("name") or "").strip()
            if not SAVE_RE.match(name) or is_hidden(name):
                return self._err(400, "Use letters, numbers, spaces, - or _ (no / \\ .. )")
            target = (ROOT / name).resolve()
            if target.parent != ROOT:
                return self._err(400, "Invalid save name")
            if target.exists():
                return self._err(409, "A save with that name already exists")
            target.mkdir()
            return self._json({"save": name}, 201)
        return self._err(404, "Not found")

    def do_PUT(self):
        parts, _ = self._parts()
        # Write one dungeon: /api/saves/<name>/dungeons
        if len(parts) == 4 and parts[:2] == ["api", "saves"] and parts[3] == "dungeons":
            d = save_dir(parts[2])
            if d is None:
                return self._err(404, "No such save")
            try:
                body = self._read_body()
            except Exception:
                return self._err(400, "Bad JSON body")
            if not body or "payload" not in body:
                return self._err(400, "Missing payload")
            slug = slugify(body.get("slug") or body.get("name") or "dungeon")
            prev = body.get("prevFile")
            if prev is not None and not FILE_RE.match(prev):
                prev = None
            fname = unique_filename(d, slug, keep=prev)
            (d / fname).write_text(
                json.dumps(body["payload"], indent=2, ensure_ascii=False), "utf-8"
            )
            # If the dungeon was renamed, drop the file that used to back it.
            if prev and prev != fname and FILE_RE.match(prev):
                old = (d / prev).resolve()
                if old.parent == d and old.exists():
                    try:
                        old.unlink()
                    except OSError:
                        pass
            return self._json({"file": fname})
        return self._err(404, "Not found")

    def do_DELETE(self):
        parts, _ = self._parts()
        # /api/saves/<name>/dungeons/<file>
        if len(parts) == 5 and parts[:2] == ["api", "saves"] and parts[3] == "dungeons":
            d = save_dir(parts[2])
            if d is None:
                return self._err(404, "No such save")
            fname = parts[4]
            if not FILE_RE.match(fname):
                return self._err(400, "Invalid file name")
            target = (d / fname).resolve()
            if target.parent != d:
                return self._err(400, "Invalid path")
            if target.exists():
                try:
                    target.unlink()
                except OSError as e:
                    return self._err(500, f"Could not delete: {e}")
            return self._json({"deleted": fname})
        return self._err(404, "Not found")


def main():
    try:  # show the banner immediately, even if stdout is piped
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass

    if not APP.exists():
        print(f"!  Cannot find {APP.name} next to this script.")
        print(f"   Expected it in: {ROOT}")
        input("Press Enter to exit...")
        return 1

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = httpd.server_address[1]
    url = f"http://127.0.0.1:{port}/"

    print("=" * 58)
    print("  ULTIMA I  ~  Dungeon Mapper")
    print("=" * 58)
    print(f"  Serving from : {ROOT}")
    saves = list_saves()
    if saves:
        print("  Saves found  : " + ", ".join(f"{s['name']} ({s['dungeons']})" for s in saves))
    else:
        print("  Saves found  : none yet (make one in the app)")
    print(f"  Open in browser: {url}")
    print("-" * 58)
    print("  Leave this window open while you map.")
    print("  Press Ctrl+C (or just close this window) to stop.")
    print("=" * 58)

    if not os.environ.get("U1_NO_BROWSER"):
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped. Your maps are saved as files in each save folder.")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
