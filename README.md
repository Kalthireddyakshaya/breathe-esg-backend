# Breathe ESG — Emissions Data Ingestion & Review Platform

A Django REST + React prototype for ingesting, normalizing, and reviewing emissions data from SAP, utility portals, and corporate travel platforms.

## Demo Credentials

| Username | Password | Role |
|----------|----------|------|
| analyst | demo1234 | Analyst |
| admin | admin1234 | Admin |

## Local Setup

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo   # creates users + sample data
python manage.py runserver
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

## Architecture

```
frontend/          React + Vite SPA
backend/
  ingestion/       Upload, parse, normalize, review
    services/
      sap_parser.py       ME2M flat-file CSV (German headers, SAP UoM codes)
      utility_parser.py   Green Button / portal billing CSV
      travel_parser.py    Concur SAE / Navan CSV
      normalizer.py       Orchestrates parsers, applies emission factors
      anomaly_detector.py Rule-based anomaly flagging
  audit/           Append-only audit event log
  users/           Organisation + User (multi-tenant)
```

## Key Design Decisions

See `docs/DECISIONS.md` for full reasoning. Short version:
- SAP: flat-file ME2M export (what clients actually send)
- Utility: portal CSV (universally available, no per-utility OAuth)
- Travel: Concur SAE format (70% market share)
- Raw data is never mutated — `RawRecord` is the source of truth
- Every review action writes an immutable `AuditEvent` with a snapshot

## Deployment

Deployed on Render. See submission email for live URL.

Environment variables required:
```
SECRET_KEY=
DATABASE_URL=
ALLOWED_HOSTS=your-domain.onrender.com
CORS_ALLOWED_ORIGINS=https://your-frontend.onrender.com
DEBUG=False
```

## Docs

- `docs/MODEL.md` — data model and design rationale
- `docs/DECISIONS.md` — every ambiguity resolved
- `docs/TRADEOFFS.md` — three deliberate omissions
- `docs/SOURCES.md` — source format research and sample data justification
