# AI Camera Analytica — MVP

Prototip funksional i ndërtuar nga specifikimi i projektit. Platforma demonstron rrjedhën:

`kamera / NVR → Edge Node → API → databazë → analytics → dashboard / raporte`

MVP-ja përdor vetëm bibliotekat standarde të Python-it, që të niset menjëherë pa instaluar paketa. Për zhvillim lokal përdoret SQLite; modeli i të dhënave është i ndarë qartë për migrim të mëvonshëm në PostgreSQL + TimescaleDB.

## Çfarë përmban

- Website publik me Home, How it Works, Features, Industries, Privacy dhe Request Demo
- Dashboard klienti me Overview, Analytics, Locations, Cameras, Reports, Alerts dhe Settings
- KPI: visitors, peak hour, average dwell dhe occupancy peak
- API për Edge Node me token për ingest të eventeve anonime
- Simulator Edge për të dërguar entry/exit events pa pasur kamerë fizike
- Tre lokacione dhe 15 ditë të dhëna demo të gjeneruara në mënyrë deterministe
- Eksport CSV, gjenerim raporti dhe menaxhim alerts
- Dizajn privacy-first: pa face recognition, biometrics ose identifikim individual
- Teste automatike për databazën dhe agregimet

## Nisja në Windows

Nga dosja e projektit:

```powershell
.\run.ps1
```

Pastaj hap:

- Website: `http://127.0.0.1:8080`
- Dashboard: `http://127.0.0.1:8080/app`
- Health API: `http://127.0.0.1:8080/api/health`

Ose me çdo Python 3.10+:

```powershell
python -m app.server
```

## Simulimi i Edge Node

Lëre serverin të hapur dhe, në një terminal të dytë, ekzekuto:

```powershell
python .\edge\simulator.py --count 20
```

Simulatori dërgon evente anonime te kamera demo e hyrjes me token-in `edge-demo-tirana`.

Shembull i eventit:

```json
{
  "camera_id": 1,
  "event_type": "entry",
  "value": 1,
  "occurred_at": "2026-08-25T12:00:00+00:00"
}
```

Header-i i kërkuar: `X-Edge-Token: edge-demo-tirana`.

## Testet

```powershell
python -m unittest discover -s tests -v
```

## Struktura

```text
app/
  analytics.py      Agregimet dhe KPI-të
  database.py       Skema, lidhja dhe të dhënat demo
  server.py         Web server + REST API
edge/
  simulator.py      Simulatori i Edge Node
public/
  index.html        Website publik
  app.html          Shell i dashboard-it
  dashboard.js      UI dhe charts
  marketing.js      Request Demo
  styles.css        Sistemi vizual responsive
api/
  *.js              Vercel Functions për dashboard-in demo
tests/
  test_app.py       Testet automatike
docs/
  architecture.md   Arkitektura dhe hapat drejt pilotit real
```

## Kufiri i këtij MVP-je

Ky version provon platformën nga eventi i Edge Node deri te KPI-ja dhe dashboard-i. Nuk dekodon ende RTSP dhe nuk ekzekuton model real computer-vision; simulatori përfaqëson rezultatin e pipeline-it `detection → tracking → business logic`. Integrimi i parë real duhet të zëvendësojë simulatorin me një worker OpenVINO ose NVIDIA DeepStream, pa ndryshuar API-në e cloud-it.

## GitHub dhe Vercel

Dosja është një repository i pavarur dhe përmban `vercel.json`, `package.json`, static assets në `public/` dhe Vercel Functions në `api/`.

Për GitHub:

```powershell
git add .
git commit -m "Initial AI Camera Analytica MVP"
git branch -M main
git remote add origin https://github.com/USERNAME/ai-camera-analytica.git
git push -u origin main
```

Pastaj në Vercel zgjidh **New Project**, importo repository-n dhe përdor konfigurimin automatik. Nuk nevojitet build command dhe root directory duhet të mbetet repository root.

Vercel deploy përmban një API demo pa databazë persistente. Veprimet si Request Demo, Generate Report dhe Resolve Alert validohen, por nuk ruhen pas invocation-it. Para përdorimit real lidhe me PostgreSQL/Supabase/Neon ose një databazë tjetër persistente.

Shiko edhe [udhëzuesin e deploy-it](docs/github-vercel.md).

