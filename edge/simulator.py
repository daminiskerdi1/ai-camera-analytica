from __future__ import annotations

import argparse
import json
import random
import time
from datetime import datetime, timezone
from urllib.request import Request, urlopen


def send_event(endpoint: str, token: str, camera_id: int, event_type: str, value: float, zone: str | None = None) -> dict:
    payload = {
        "camera_id": camera_id,
        "event_type": event_type,
        "value": value,
        "occurred_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    }
    if zone:
        payload["zone"] = zone
    request = Request(
        endpoint.rstrip("/") + "/api/edge/events",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "X-Edge-Token": token},
        method="POST",
    )
    with urlopen(request, timeout=5) as response:
        return json.loads(response.read())


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulate anonymous Edge AI camera events.")
    parser.add_argument("--endpoint", default="http://127.0.0.1:8080")
    parser.add_argument("--token", default="edge-demo-tirana")
    parser.add_argument("--camera-id", type=int, default=1)
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--interval", type=float, default=0.4)
    args = parser.parse_args()
    rng = random.Random()
    for index in range(args.count):
        event_type = "entry" if rng.random() > 0.35 else "exit"
        result = send_event(args.endpoint, args.token, args.camera_id, event_type, 1)
        print(f"{index + 1}/{args.count}: {event_type} -> event {result['event_id']}")
        time.sleep(args.interval)


if __name__ == "__main__":
    main()

