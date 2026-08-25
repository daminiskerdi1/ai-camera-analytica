# Publikimi në GitHub dhe Vercel

## 1. Krijo repository-n në GitHub

Në GitHub krijo një repository bosh me emrin `ai-camera-analytica`. Mos shto README ose `.gitignore` nga GitHub, sepse projekti i përmban tashmë.

Nga terminali, brenda dosjes së projektit:

```powershell
git add .
git commit -m "Initial AI Camera Analytica MVP"
git branch -M main
git remote add origin https://github.com/USERNAME/ai-camera-analytica.git
git push -u origin main
```

Zëvendëso `USERNAME` me emrin e llogarisë ose organizatës tënde.

## 2. Importo projektin në Vercel

1. Hape Vercel dhe zgjidh **New Project**.
2. Importo repository-n `ai-camera-analytica` nga GitHub.
3. Lëre **Framework Preset** si `Other`.
4. Lëre **Root Directory** si `./`.
5. Mos vendos Build Command ose Output Directory.
6. Zgjidh **Deploy**.

Vercel do të publikojë automatikisht skedarët në `public/` dhe funksionet në `api/`. Çdo push i ardhshëm në GitHub do të krijojë deployment të ri.

## 3. Çfarë funksionon në Vercel

- Website publik
- Dashboard dhe të gjitha faqet e navigimit
- KPI dhe grafikë demo
- Locations, Cameras, Reports dhe Alerts
- CSV export
- Validimi i Request Demo dhe veprimeve demo

## 4. Kufizimi i databazës

API-ja e Vercel është stateless. Të dhënat demo gjenerohen nga `api/_data.js`; Request Demo dhe ndryshimet e dashboard-it nuk ruhen përgjithmonë.

Për versionin e prodhimit:

- krijo PostgreSQL në Neon, Supabase ose ofrues tjetër;
- shto `DATABASE_URL` në Vercel Environment Variables;
- zhvendos organizations, locations, cameras, events, reports dhe alerts në databazë;
- shto authentication dhe role-based access;
- mos ruaj RTSP credentials në frontend ose GitHub.

## 5. Domain-i

Pas deploy-it, te **Project Settings → Domains**, shto domain-in ose subdomain-in. Një strukturë e rekomanduar është:

- `aicameraanalytica.com` për website-in publik
- `app.aicameraanalytica.com` për platformën e klientit në fazën e ardhshme

