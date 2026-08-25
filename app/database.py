from __future__ import annotations

import math
import random
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "data" / "analytics.db"


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS organizations (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    plan TEXT NOT NULL DEFAULT 'Pro',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id),
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    role TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS locations (
    id INTEGER PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id),
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    business_type TEXT NOT NULL,
    capacity INTEGER NOT NULL DEFAULT 100
);

CREATE TABLE IF NOT EXISTS edge_nodes (
    id INTEGER PRIMARY KEY,
    location_id INTEGER NOT NULL REFERENCES locations(id),
    name TEXT NOT NULL,
    token TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'online',
    last_seen TEXT
);

CREATE TABLE IF NOT EXISTS cameras (
    id INTEGER PRIMARY KEY,
    location_id INTEGER NOT NULL REFERENCES locations(id),
    edge_node_id INTEGER REFERENCES edge_nodes(id),
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    stream_url TEXT,
    status TEXT NOT NULL DEFAULT 'online',
    last_seen TEXT
);

CREATE TABLE IF NOT EXISTS zones (
    id INTEGER PRIMARY KEY,
    camera_id INTEGER NOT NULL REFERENCES cameras(id),
    name TEXT NOT NULL,
    zone_type TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    organization_id INTEGER NOT NULL REFERENCES organizations(id),
    location_id INTEGER NOT NULL REFERENCES locations(id),
    camera_id INTEGER REFERENCES cameras(id),
    event_type TEXT NOT NULL,
    value REAL NOT NULL DEFAULT 1,
    zone TEXT,
    occurred_at TEXT NOT NULL,
    received_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_events_location_time
ON analytics_events(location_id, occurred_at);

CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    location_id INTEGER NOT NULL REFERENCES locations(id),
    report_type TEXT NOT NULL,
    period_start TEXT NOT NULL,
    period_end TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    location_id INTEGER NOT NULL REFERENCES locations(id),
    severity TEXT NOT NULL,
    alert_type TEXT NOT NULL,
    message TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS demo_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    company TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT,
    business_type TEXT,
    locations INTEGER,
    cameras INTEGER,
    created_at TEXT NOT NULL
);
"""


class ConnectionSession:
    """Context manager that commits or rolls back and always closes SQLite."""

    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.connection: sqlite3.Connection | None = None

    def __enter__(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        return self.connection

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        assert self.connection is not None
        try:
            if exc_type is None:
                self.connection.commit()
            else:
                self.connection.rollback()
        finally:
            self.connection.close()


def connect(path: Path | str = DEFAULT_DB) -> ConnectionSession:
    return ConnectionSession(path)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def initialize(path: Path | str = DEFAULT_DB, seed: bool = True) -> None:
    with connect(path) as connection:
        connection.executescript(SCHEMA)
        count = connection.execute("SELECT COUNT(*) FROM organizations").fetchone()[0]
        if seed and count == 0:
            seed_demo(connection)


def seed_demo(connection: sqlite3.Connection) -> None:
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    connection.execute(
        "INSERT INTO organizations(id, name, plan, created_at) VALUES(1, ?, ?, ?)",
        ("Adriatik Hospitality", "Pro", now.isoformat()),
    )
    connection.execute(
        "INSERT INTO users(id, organization_id, name, email, role) VALUES(1, 1, ?, ?, ?)",
        ("Elira Hoxha", "demo@aicamera.local", "business_admin"),
    )
    locations = [
        (1, 1, "Blloku Flagship", "Tiranë", "Restaurant", 140),
        (2, 1, "Durrës Seaside", "Durrës", "Beach Bar", 220),
        (3, 1, "Korçë Center", "Korçë", "Café", 85),
    ]
    connection.executemany(
        "INSERT INTO locations(id, organization_id, name, city, business_type, capacity) VALUES(?, ?, ?, ?, ?, ?)",
        locations,
    )
    nodes = [
        (1, 1, "Edge-TIR-01", "edge-demo-tirana", "online", now.isoformat()),
        (2, 2, "Edge-DR-01", "edge-demo-durres", "online", now.isoformat()),
        (3, 3, "Edge-KO-01", "edge-demo-korce", "warning", (now - timedelta(minutes=18)).isoformat()),
    ]
    connection.executemany(
        "INSERT INTO edge_nodes(id, location_id, name, token, status, last_seen) VALUES(?, ?, ?, ?, ?, ?)",
        nodes,
    )
    cameras = [
        (1, 1, 1, "Entrance Camera", "entrance", "rtsp://nvr/entrance", "online", now.isoformat()),
        (2, 1, 1, "Main Floor Camera", "zone", "rtsp://nvr/main-floor", "online", now.isoformat()),
        (3, 1, 1, "Terrace Camera", "zone", "rtsp://nvr/terrace", "online", now.isoformat()),
        (4, 1, 1, "Checkout Camera", "occupancy", "rtsp://nvr/checkout", "offline", (now - timedelta(hours=2)).isoformat()),
        (5, 2, 2, "Beach Entrance", "entrance", "rtsp://nvr/beach-entry", "online", now.isoformat()),
        (6, 2, 2, "Deck Area", "zone", "rtsp://nvr/deck", "online", now.isoformat()),
        (7, 3, 3, "Café Entrance", "entrance", "rtsp://nvr/cafe-entry", "online", now.isoformat()),
    ]
    connection.executemany(
        "INSERT INTO cameras(id, location_id, edge_node_id, name, role, stream_url, status, last_seen) VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
        cameras,
    )
    zones = [(1, 2, "Main Floor", "dwell"), (2, 3, "Terrace", "dwell"), (3, 6, "Deck", "dwell")]
    connection.executemany("INSERT INTO zones(id, camera_id, name, zone_type) VALUES(?, ?, ?, ?)", zones)

    rng = random.Random(42)
    for location_id, base, camera_id in ((1, 20, 1), (2, 28, 5), (3, 12, 7)):
        for day_offset in range(14, -1, -1):
            day = now - timedelta(days=day_offset)
            weekday_factor = 1.22 if day.weekday() in (4, 5) else 0.94
            for hour in range(8, 24):
                peak = math.exp(-((hour - 20) ** 2) / 10)
                lunch = 0.55 * math.exp(-((hour - 13) ** 2) / 7)
                entries = max(1, int((base * (0.35 + peak + lunch)) * weekday_factor + rng.randint(-4, 5)))
                event_time = day.replace(hour=hour)
                values = [
                    ("entry", entries, None),
                    ("exit", max(0, entries + rng.randint(-2, 2)), None),
                    ("dwell_minutes", round(42 + peak * 30 + rng.uniform(-6, 6), 1), "Main Floor"),
                    ("occupancy", max(2, int(entries * (1.8 + peak))), None),
                ]
                for event_type, value, zone in values:
                    connection.execute(
                        """INSERT INTO analytics_events
                        (organization_id, location_id, camera_id, event_type, value, zone, occurred_at, received_at)
                        VALUES(1, ?, ?, ?, ?, ?, ?, ?)""",
                        (location_id, camera_id, event_type, value, zone, event_time.isoformat(), now.isoformat()),
                    )

    for location_id in (1, 2, 3):
        for report_type, days in (("Daily", 1), ("Weekly", 7), ("Monthly", 30)):
            connection.execute(
                "INSERT INTO reports(location_id, report_type, period_start, period_end, status, created_at) VALUES(?, ?, ?, ?, 'ready', ?)",
                (location_id, report_type, (now - timedelta(days=days)).isoformat(), now.isoformat(), now.isoformat()),
            )
    alerts = [
        (1, "high", "camera_offline", "Checkout Camera has been offline for 2 hours.", "open", now.isoformat()),
        (2, "medium", "traffic_increase", "Traffic is 41% higher than the usual Tuesday baseline.", "open", now.isoformat()),
        (3, "medium", "edge_warning", "Edge node connectivity is unstable.", "open", now.isoformat()),
    ]
    connection.executemany(
        "INSERT INTO alerts(location_id, severity, alert_type, message, status, created_at) VALUES(?, ?, ?, ?, ?, ?)",
        alerts,
    )
