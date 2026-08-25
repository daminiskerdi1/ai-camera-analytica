from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone


def _rows(connection: sqlite3.Connection, query: str, params: tuple = ()) -> list[dict]:
    return [dict(row) for row in connection.execute(query, params).fetchall()]


def dashboard(connection: sqlite3.Connection, location_id: int, days: int = 1) -> dict:
    end = datetime.now(timezone.utc).replace(microsecond=0)
    start = end - timedelta(days=days)
    previous_start = start - timedelta(days=days)
    params = (location_id, start.isoformat(), end.isoformat())

    totals = connection.execute(
        """SELECT
        COALESCE(SUM(CASE WHEN event_type='entry' THEN value END), 0) AS visitors,
        COALESCE(AVG(CASE WHEN event_type='dwell_minutes' THEN value END), 0) AS avg_dwell,
        COALESCE(MAX(CASE WHEN event_type='occupancy' THEN value END), 0) AS occupancy_peak
        FROM analytics_events WHERE location_id=? AND occurred_at BETWEEN ? AND ?""",
        params,
    ).fetchone()
    previous_visitors = connection.execute(
        """SELECT COALESCE(SUM(value), 0) FROM analytics_events
        WHERE location_id=? AND event_type='entry' AND occurred_at BETWEEN ? AND ?""",
        (location_id, previous_start.isoformat(), start.isoformat()),
    ).fetchone()[0]
    visitors = round(totals["visitors"])
    change = round(((visitors - previous_visitors) / previous_visitors) * 100, 1) if previous_visitors else 0

    hourly = _rows(
        connection,
        """SELECT substr(occurred_at, 12, 2) AS hour, ROUND(SUM(value)) AS visitors
        FROM analytics_events WHERE location_id=? AND event_type='entry' AND occurred_at BETWEEN ? AND ?
        GROUP BY substr(occurred_at, 12, 2) ORDER BY hour""",
        params,
    )
    peak = max(hourly, key=lambda item: item["visitors"], default={"hour": "--", "visitors": 0})
    daily = _rows(
        connection,
        """SELECT substr(occurred_at, 1, 10) AS day, ROUND(SUM(value)) AS visitors
        FROM analytics_events WHERE location_id=? AND event_type='entry' AND occurred_at >= ?
        GROUP BY substr(occurred_at, 1, 10) ORDER BY day""",
        (location_id, (end - timedelta(days=7)).isoformat()),
    )
    zones = _rows(
        connection,
        """SELECT COALESCE(zone, 'General') AS zone, ROUND(AVG(value), 1) AS dwell
        FROM analytics_events WHERE location_id=? AND event_type='dwell_minutes' AND occurred_at BETWEEN ? AND ?
        GROUP BY zone ORDER BY dwell DESC""",
        params,
    )
    health = connection.execute(
        """SELECT
        SUM(CASE WHEN status='online' THEN 1 ELSE 0 END) AS online,
        COUNT(*) AS total FROM cameras WHERE location_id=?""",
        (location_id,),
    ).fetchone()
    return {
        "period": {"days": days, "start": start.isoformat(), "end": end.isoformat()},
        "kpis": {
            "visitors": visitors,
            "visitor_change": change,
            "peak_hour": f"{peak['hour']}:00" if peak["hour"] != "--" else "--",
            "avg_dwell": round(totals["avg_dwell"], 1),
            "occupancy_peak": round(totals["occupancy_peak"]),
        },
        "hourly": hourly,
        "daily": daily,
        "zones": zones,
        "camera_health": dict(health),
    }


def list_locations(connection: sqlite3.Connection) -> list[dict]:
    return _rows(
        connection,
        """SELECT l.*, COUNT(c.id) AS cameras,
        SUM(CASE WHEN c.status='online' THEN 1 ELSE 0 END) AS cameras_online
        FROM locations l LEFT JOIN cameras c ON c.location_id=l.id
        GROUP BY l.id ORDER BY l.name""",
    )


def list_cameras(connection: sqlite3.Connection, location_id: int | None = None) -> list[dict]:
    query = """SELECT c.id, c.location_id, l.name AS location_name, c.name, c.role, c.status, c.last_seen,
    e.name AS edge_node FROM cameras c JOIN locations l ON l.id=c.location_id
    LEFT JOIN edge_nodes e ON e.id=c.edge_node_id"""
    params: tuple = ()
    if location_id:
        query += " WHERE c.location_id=?"
        params = (location_id,)
    return _rows(connection, query + " ORDER BY l.name, c.name", params)


def list_reports(connection: sqlite3.Connection, location_id: int | None = None) -> list[dict]:
    query = """SELECT r.*, l.name AS location_name FROM reports r
    JOIN locations l ON l.id=r.location_id"""
    params: tuple = ()
    if location_id:
        query += " WHERE r.location_id=?"
        params = (location_id,)
    return _rows(connection, query + " ORDER BY r.created_at DESC", params)


def list_alerts(connection: sqlite3.Connection) -> list[dict]:
    return _rows(
        connection,
        """SELECT a.*, l.name AS location_name FROM alerts a
        JOIN locations l ON l.id=a.location_id ORDER BY a.created_at DESC""",
    )

