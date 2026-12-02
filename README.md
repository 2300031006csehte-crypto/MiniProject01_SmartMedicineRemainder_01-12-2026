# MediPal – Smart Medicine Reminder

MediPal is a production-ready, elderly-friendly, three-tier Smart Medicine Reminder web application built for patients, senior citizens, and family caregivers.

> **Workspace Note:** No pre-existing CLI files were present in `D:\calibo\MediPal`. MediPal includes both the full-stack three-tier web application and a shared CLI entrypoint (`backend/app/cli.py`) powered by the same backend business logic services.

---

## Architecture Overview

1. **Tier 1 – Presentation Layer (`frontend/`)**
   - React 18 + Vite + Tailwind CSS + React Router + Axios + React Hook Form + Recharts + Lucide Icons
   - Soft Pastel, senior-accessible UI (`#F8F7FF`, `#EEF5FF`, `#A99BEA`, `#A9C9F5`, `#F5DDF0`, `#26344A`, `#FFFFFF`), 18px+ typography, large clickable controls, keyboard focus indicators, and `prefers-reduced-motion` support.
   - Patient Dashboard, Caregiver Monitoring Hub, Medicine & Prescription Management, Smart Scheduling, Notification Center, History Timeline, MediPal AI Assistant, Reports & CSV Export.

2. **Tier 2 – Application Layer (`backend/`)**
   - FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Supabase Auth JWT Verification + APScheduler Background Worker + Google Gemini API (`google-genai`, `gemini-3.8-flash`)
   - Modular separation of concerns across `models/`, `schemas/`, `routes/`, `services/`, `workers/`, `core/`, and `utils/`.
   - Interactive Swagger API documentation at `/docs` and health check at `/api/health`.

3. **Tier 3 – Database & Auth Layer (`supabase/migrations/`)**
   - Supabase PostgreSQL + Supabase Auth + Row Level Security (RLS)
   - Tables: `profiles`, `patients`, `caregivers`, `caregiver_patients`, `medicines`, `prescriptions`, `reminders`, `medication_logs`, `notifications`, `ai_insights`.

---

## Folder Structure

```text
Medipal/
├── backend/
│   ├── app/
│   │   ├── core/            # JWT verification, RBAC dependencies, rate limiting
│   │   ├── models/          # SQLAlchemy ORM models
│   │   ├── routes/          # FastAPI REST endpoints
│   │   ├── schemas/         # Pydantic request/response schemas
│   │   ├── services/        # Medicine, reminder, notification, adherence, AI, auth logic
│   │   ├── utils/           # Timezone, validators, SMTP/Resend email helpers
│   │   ├── workers/         # Persistent APScheduler reminder worker
│   │   ├── cli.py           # CLI utility reusing backend services
│   │   ├── config.py        # Environment settings
│   │   ├── database.py      # SQLAlchemy engine & session management
│   │   └── main.py          # FastAPI entrypoint
│   ├── tests/               # Pytest unit & integration tests
│   ├── .env.example
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── assets/          # Healthcare SVG illustrations
│   │   ├── components/      # Reusable UI components & responsive AppLayout
│   │   ├── context/         # AuthContext
│   │   ├── hooks/           # Browser Notification hook
│   │   ├── pages/           # All Patient, Caregiver, Auth, AI & Report pages
│   │   ├── routes/          # Role-based ProtectedRoute
│   │   ├── services/        # Axios API & Supabase client wrappers
│   │   ├── styles/          # Tailwind & accessibility CSS
│   │   ├── tests/           # Vitest + React Testing Library tests
│   │   └── utils/           # Date formatting & CSV export helpers
│   ├── .env.example
│   ├── package.json
│   ├── tailwind.config.js
│   ├── vercel.json
│   └── vite.config.js
├── supabase/
│   └── migrations/
│       ├── 001_initial_schema.sql
│       ├── 002_rls_policies.sql
│       └── 003_seed_data.sql
├── render.yaml
└── README.md
```

---

## Database Setup (Supabase PostgreSQL)

1. Create a Supabase project at [supabase.com](https://supabase.com).
2. In the **Supabase SQL Editor**, run the migration scripts in order:
   1. `supabase/migrations/001_initial_schema.sql`
   2. `supabase/migrations/002_rls_policies.sql`
   3. *(Optional after registering a patient & caregiver)* `supabase/migrations/003_seed_data.sql`
3. Copy your Supabase credentials from **Project Settings -> API** and **Project Settings -> Database**:
   - `SUPABASE_URL`
   - `SUPABASE_ANON_KEY`
   - `SUPABASE_SERVICE_ROLE_KEY` (backend only — **never** expose in `frontend/`)
   - `SUPABASE_JWT_SECRET` (from JWT Settings)
   - `DATABASE_URL` (`postgresql+psycopg://postgres:<password>@db.<project-ref>.supabase.co:5432/postgres?sslmode=require`)

---

## Local Development Setup

### 1. Backend API

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Fill in DATABASE_URL, SUPABASE_*, GEMINI_API_KEY
uvicorn app.main:app --reload --port 8000
```

Swagger UI will be available at `http://localhost:8000/docs`.

### 2. Dedicated Background Reminder Worker

Run the persistent reminder scheduler in a separate terminal:

```bash
cd backend
.venv\Scripts\activate
python -m app.workers.reminder_worker
```

### 3. Frontend Web App

```bash
cd frontend
npm install
copy .env.example .env   # Set VITE_API_BASE_URL=http://localhost:8000
npm run dev
```

Open `http://localhost:5173`.

---

## Running Tests

### Backend (`pytest`)

```bash
cd backend
.venv\Scripts\python.exe -m pytest -v
```

### Frontend (`vitest`)

```bash
cd frontend
npm test
npm run build
```

---

## Notification Providers & Limitations

- **Browser Notifications:** Require explicit user permission (`Notification.requestPermission()`). As standard across web browsers, browser notifications only appear while the user's browser is open (or service-worker push is subscribed). MediPal clearly informs the user of this when enabling browser alerts.
- **Email Notifications:** Handled server-side by the dedicated background worker via SMTP (`SMTP_HOST`, `SMTP_USERNAME`, `SMTP_PASSWORD`) or Resend (`EMAIL_PROVIDER=resend`, `RESEND_API_KEY`). If no email provider credentials are configured, MediPal records all notifications safely in PostgreSQL (`notifications` table) so in-app alerts always work without failing the worker.

---

## Deployment Instructions

### 1. Supabase (Database & Auth)

- Run `001_initial_schema.sql` and `002_rls_policies.sql` in Supabase SQL Editor.
- Under **Authentication -> URL Configuration**, set **Site URL** to your Vercel domain (e.g. `https://medipal.vercel.app`) and add `https://medipal.vercel.app/reset-password` to **Redirect URLs**.

### 2. Render (Backend API + Background Worker)

- Connect this repository on [Render](https://render.com) using the included `render.yaml` Blueprint (creates both `medipal-api` web service and `medipal-reminder-worker` background worker).
- Configure secret environment variables on both services:
  - `DATABASE_URL`
  - `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`
  - `GEMINI_API_KEY` (API service)
  - `FRONTEND_URL` and `CORS_ORIGINS` (matching your Vercel URL)
  - Email variables (`SMTP_*` or `RESEND_API_KEY`)

### 3. Vercel (Frontend)

- Import `frontend/` as the Root Directory on [Vercel](https://vercel.com).
- Build command: `npm run build` · Output directory: `dist`
- Set environment variables in Vercel:
  - `VITE_API_BASE_URL=https://<your-render-api>.onrender.com`
  - `VITE_SUPABASE_URL=https://<your-project>.supabase.co`
  - `VITE_SUPABASE_ANON_KEY=<your-supabase-anon-key>`
- `frontend/vercel.json` is already included for SPA client-side routing.

---

## AI Safety Notes

- MediPal AI Assistant uses `gemini-3.8-flash` via the official `google-genai` SDK (`client.interactions.create`) strictly on the FastAPI backend.
- All responses are grounded in real database adherence records (`reminders`, `prescriptions`, `medication_logs`).
- System instructions strictly forbid diagnosing medical conditions, prescribing medicines, changing dosages/frequencies, or recommending stopping prescribed treatments.
