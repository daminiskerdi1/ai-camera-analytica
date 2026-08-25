# Arkitektura e MVP-së

## Rrjedha e të dhënave

1. Kamera ose NVR ekspozon një RTSP stream brenda rrjetit të biznesit.
2. Edge Node dekodon frames dhe kryen person detection + tracking lokalisht.
3. Business logic prodhon evente anonime: `entry`, `exit`, `dwell_minutes`, `occupancy` dhe `zone_visit`.
4. Eventet dërgohen me HTTPS dhe token të Edge Node te `/api/edge/events`.
5. Cloud API verifikon që token-i dhe kamera i përkasin të njëjtit node/lokacion.
6. Eventi ruhet dhe dashboard-i e agregojnë sipas intervalit të kërkuar.

## Modulet aktuale

- `database.py`: organizations, users, locations, edge_nodes, cameras, zones, analytics_events, reports, alerts dhe demo_requests.
- `analytics.py`: agregime sipas lokacionit dhe periudhës, hourly/daily trends dhe health summary.
- `server.py`: API, validim bazë, static hosting dhe CSV export.
- `edge/simulator.py`: zëvendësues i përkohshëm për pipeline-in real të computer vision.

## Kontrata Edge → Cloud

Endpoint: `POST /api/edge/events`

Event types të lejuara:

- `entry`
- `exit`
- `dwell_minutes`
- `occupancy`
- `zone_visit`

Videoja, fytyrat dhe identiteti i personave nuk janë pjesë e kontratës.

## Hapi i ardhshëm për pilot real

1. Shto RTSP ingest me FFmpeg/GStreamer.
2. Shto person detection me OpenVINO në Intel Mini PC.
3. Shto tracker dhe virtual line për ENTRY/EXIT.
4. Ruaj eventet në local queue kur interneti mungon.
5. Sinkronizo queue-n me endpoint-in ekzistues.
6. Mat FPS, latency, precision dhe gabimet për 1–4 kamera.
7. Migro cloud storage nga SQLite në PostgreSQL + TimescaleDB.
8. Shto authentication me session/JWT dhe role-based access.

## Vendime privacy

- Anonymous detections dhe aggregated analytics janë default.
- Face recognition dhe biometrics janë jashtë MVP-së.
- RTSP credentials qëndrojnë në Edge Node.
- Videoja e plotë nuk dërgohet në cloud.
- Në prodhim duhen TLS, token rotation, audit logs, retention policy dhe encryption at rest.

