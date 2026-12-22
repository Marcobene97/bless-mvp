"""Loopback web app: landing capture page + internal dashboard + JSON API."""
from __future__ import annotations

import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import analysis, db

STATIC = os.path.join(os.path.dirname(os.path.realpath(__file__)), "static")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def make_handler(get_db, conn_factory):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def send_json(self, obj, code=200):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def send_file(self, name):
            p = os.path.join(STATIC, name)
            if not os.path.exists(p):
                self.send_error(404); return
            with open(p, "rb") as fh:
                body = fh.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?")[0]
            if path in ("/", "/index.html"):
                return self.send_file("index.html")
            if path in ("/app", "/dashboard"):
                return self.send_file("dashboard.html")
            conn = conn_factory()
            try:
                if path == "/api/pets":
                    return self.send_json({"pets": db.list_pets(conn)})
                if path.startswith("/api/report/"):
                    pid = int(path.rsplit("/", 1)[1])
                    try:
                        return self.send_json(analysis.pet_report(conn, pid))
                    except KeyError:
                        return self.send_json({"error": "not found"}, 404)
                if path == "/api/leads":
                    leads = db.list_leads(conn)
                    return self.send_json({"count": len(leads), "leads": leads})
                if path == "/api/leads/stats":
                    return self.send_json(db.lead_stats(conn))
                if path == "/api/health":
                    return self.send_json({"ok": True})
            finally:
                conn.close()
            self.send_error(404)

        def do_POST(self):
            path = self.path.split("?")[0]
            n = int(self.headers.get("Content-Length", "0") or 0)
            try:
                payload = json.loads(self.rfile.read(n) or b"{}")
            except json.JSONDecodeError:
                return self.send_json({"error": "bad json"}, 400)
            if path == "/api/lead":
                email = (payload.get("email") or "").strip()
                species = payload.get("species") if payload.get("species") in ("dog", "cat") else None
                tier = payload.get("tier") if payload.get("tier") in ("good", "better", "best") else None
                if not EMAIL_RE.match(email):
                    return self.send_json({"error": "valid email required"}, 400)
                conn = conn_factory()
                try:
                    db.add_lead(conn, email, species, tier)
                finally:
                    conn.close()
                return self.send_json({"ok": True})
            if path == "/api/pet":
                name = (payload.get("name") or "").strip()
                species = payload.get("species")
                if not name or species not in ("dog", "cat"):
                    return self.send_json({"error": "name and species (dog|cat) required"}, 400)
                conn = conn_factory()
                try:
                    pid = db.add_pet(conn, name, species, payload.get("birth_year"), payload.get("weight_kg"))
                finally:
                    conn.close()
                return self.send_json({"ok": True, "id": pid})
            self.send_error(404)
    return Handler


def serve(port: int = 8891, db_path: str | None = None):
    def factory():
        return db.connect(db_path)
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(None, factory))
    print(f"bless-mvp on http://127.0.0.1:{port}  (db: {db_path or db.DEFAULT_DB})")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return srv
