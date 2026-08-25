from __future__ import annotations

import csv
import io
import json
import mimetypes
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from app.analytics import dashboard, list_alerts, list_cameras, list_locations, list_reports
from app.database import DEFAULT_DB, connect, initialize, utc_now


ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "public"
DB_PATH = Path(os.getenv("ACA_DB_PATH", DEFAULT_DB))


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        self.status = status
        self.message = message


class Handler(BaseHTTPRequestHandler):
    server_version = "AI-Camera-Analytica/0.1"

    def log_message(self, fmt: str, *args) -> None:
        print(f"[{self.log_date_time_string()}] {fmt % args}")

    def _json(self, payload, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            return json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError) as exc:
            raise ApiError(400, "Invalid JSON body") from exc

    def _serve_file(self, file_path: Path) -> None:
        try:
            resolved = file_path.resolve()
            resolved.relative_to(STATIC.resolve())
            body = resolved.read_bytes()
        except (FileNotFoundError, ValueError):
            self.send_error(404)
            return
        content_type = mimetypes.guess_type(resolved.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    @staticmethod
    def _int(query: dict, name: str, default: int) -> int:
        try:
            return int(query.get(name, [default])[0])
        except (TypeError, ValueError) as exc:
            raise ApiError(400, f"Invalid {name}") from exc

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        try:
            if parsed.path == "/api/health":
                self._json({"status": "ok", "service": "AI Camera Analytica", "time": utc_now()})
            elif parsed.path == "/api/dashboard":
                location_id = self._int(query, "location_id", 1)
                days = min(max(self._int(query, "days", 1), 1), 30)
                with connect(DB_PATH) as db:
                    self._json(dashboard(db, location_id, days))
            elif parsed.path == "/api/locations":
                with connect(DB_PATH) as db:
                    self._json(list_locations(db))
            elif parsed.path == "/api/cameras":
                location_id = self._int(query, "location_id", 0) or None
                with connect(DB_PATH) as db:
                    self._json(list_cameras(db, location_id))
            elif parsed.path == "/api/reports":
                location_id = self._int(query, "location_id", 0) or None
                with connect(DB_PATH) as db:
                    self._json(list_reports(db, location_id))
            elif parsed.path == "/api/alerts":
                with connect(DB_PATH) as db:
                    self._json(list_alerts(db))
            elif parsed.path == "/api/export/traffic.csv":
                self._traffic_csv(self._int(query, "location_id", 1))
            elif parsed.path in ("/", "/index.html"):
                self._serve_file(STATIC / "index.html")
            elif parsed.path in ("/app", "/app/"):
                self._serve_file(STATIC / "app.html")
            else:
                relative = parsed.path.lstrip("/")
                self._serve_file(STATIC / relative)
        except ApiError as exc:
            self._json({"error": exc.message}, exc.status)
        except sqlite3.Error as exc:
            self._json({"error": "Database error", "detail": str(exc)}, 500)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/api/edge/events":
                self._ingest_event(self._body())
            elif parsed.path == "/api/demo/request":
                self._demo_request(self._body())
            elif parsed.path == "/api/reports/generate":
                self._generate_report(self._body())
            elif parsed.path.startswith("/api/alerts/") and parsed.path.endswith("/resolve"):
                alert_id = int(parsed.path.split("/")[3])
                with connect(DB_PATH) as db:
                    changed = db.execute("UPDATE alerts SET status='resolved' WHERE id=?", (alert_id,)).rowcount
                self._json({"updated": bool(changed)})
            else:
                self._json({"error": "Not found"}, 404)
        except ApiError as exc:
            self._json({"error": exc.message}, exc.status)
        except (ValueError, sqlite3.Error) as exc:
            self._json({"error": "Request failed", "detail": str(exc)}, 400)

    def _ingest_event(self, payload: dict) -> None:
        token = self.headers.get("X-Edge-Token", "")
        required = ("camera_id", "event_type", "value", "occurred_at")
        if any(name not in payload for name in required):
            raise ApiError(400, f"Required fields: {', '.join(required)}")
        allowed = {"entry", "exit", "dwell_minutes", "occupancy", "zone_visit"}
        if payload["event_type"] not in allowed:
            raise ApiError(422, "Unsupported event_type")
        with connect(DB_PATH) as db:
            camera = db.execute(
                """SELECT c.id, c.location_id, l.organization_id, c.edge_node_id
                FROM cameras c JOIN locations l ON l.id=c.location_id
                JOIN edge_nodes e ON e.id=c.edge_node_id
                WHERE c.id=? AND e.token=?""",
                (payload["camera_id"], token),
            ).fetchone()
            if not camera:
                raise ApiError(401, "Invalid edge token or camera")
            db.execute(
                """INSERT INTO analytics_events
                (organization_id, location_id, camera_id, event_type, value, zone, occurred_at, received_at)
                VALUES(?, ?, ?, ?, ?, ?, ?, ?)""",
                (camera["organization_id"], camera["location_id"], camera["id"], payload["event_type"],
                 float(payload["value"]), payload.get("zone"), payload["occurred_at"], utc_now()),
            )
            db.execute("UPDATE edge_nodes SET status='online', last_seen=? WHERE id=?", (utc_now(), camera["edge_node_id"]))
            event_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        self._json({"accepted": True, "event_id": event_id}, HTTPStatus.CREATED)

    def _demo_request(self, payload: dict) -> None:
        for field in ("name", "company", "email"):
            if not str(payload.get(field, "")).strip():
                raise ApiError(400, f"{field} is required")
        with connect(DB_PATH) as db:
            db.execute(
                """INSERT INTO demo_requests
                (name, company, email, phone, business_type, locations, cameras, created_at)
                VALUES(?, ?, ?, ?, ?, ?, ?, ?)""",
                (payload["name"], payload["company"], payload["email"], payload.get("phone"),
                 payload.get("business_type"), payload.get("locations"), payload.get("cameras"), utc_now()),
            )
        self._json({"submitted": True, "message": "Demo request received."}, HTTPStatus.CREATED)

    def _generate_report(self, payload: dict) -> None:
        location_id = int(payload.get("location_id", 1))
        report_type = payload.get("report_type", "Custom")
        now = datetime.now(timezone.utc).replace(microsecond=0)
        days = {"Daily": 1, "Weekly": 7, "Monthly": 30}.get(report_type, 7)
        with connect(DB_PATH) as db:
            db.execute(
                "INSERT INTO reports(location_id, report_type, period_start, period_end, status, created_at) VALUES(?, ?, ?, ?, 'ready', ?)",
                (location_id, report_type, (now - timedelta(days=days)).isoformat(), now.isoformat(), now.isoformat()),
            )
            report_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        self._json({"created": True, "report_id": report_id}, HTTPStatus.CREATED)

    def _traffic_csv(self, location_id: int) -> None:
        with connect(DB_PATH) as db:
            rows = db.execute(
                """SELECT occurred_at, event_type, value, zone FROM analytics_events
                WHERE location_id=? ORDER BY occurred_at DESC LIMIT 1000""",
                (location_id,),
            ).fetchall()
        stream = io.StringIO()
        writer = csv.writer(stream)
        writer.writerow(("occurred_at", "event_type", "value", "zone"))
        writer.writerows(tuple(row) for row in rows)
        body = stream.getvalue().encode("utf-8-sig")
        self.send_response(200)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Disposition", f'attachment; filename="traffic-location-{location_id}.csv"')
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def run(host: str = "127.0.0.1", port: int = 8080) -> None:
    initialize(DB_PATH)
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"AI Camera Analytica running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run(os.getenv("ACA_HOST", "127.0.0.1"), int(os.getenv("ACA_PORT", "8080")))
