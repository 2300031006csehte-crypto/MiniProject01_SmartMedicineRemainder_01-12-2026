# MediPal Free-Tier Deployment Guide (Cloudflare Pages + Vercel Hobby + Supabase)

This guide deploys MediPal with **zero paid hosting or billing accounts**:
- **Frontend:** Cloudflare Pages (Free)
- **Backend API:** Vercel Hobby (Python Serverless Functions)
- **Database & Auth:** Existing Supabase Free project
- **Scheduled Reminders:** Supabase `pg_cron` + `pg_net` calling `/api/cron/process-reminders`

> Existing Docker files (`docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile`) and local `reminder_worker.py` remain intact for local development.

---

## Step 1: Push Your Code to GitHub

Review your `git status` and commit/push only after inspecting changed files (`.env` files are ignored by `.gitignore` and must never be committed):

```powershell
cd d:\calibo\MediPal
git status
git add .
git commit -m "Configure Cloudflare Pages, Vercel serverless FastAPI, and Supabase cron"
git push origin main
```

---

## Step 2: Deploy Backend on Vercel (Hobby Free)

1. Sign in to [vercel.com](https://vercel.com) with GitHub (Hobby plan — no payment method needed).
2. Click **Add New -> Project** and import `PradeepthiPathuri/MiniProject01_SmartMedicineRemainder_01-12-2026`.
3. Set **Root Directory** to **`backend`**.
   - Vercel automatically detects `backend/api/index.py`, `backend/vercel.json`, and `backend/requirements.txt`.
   - `backend/.vercelignore` excludes `.venv/`, `.env`, `tests/`, and `Dockerfile`.
4. Add **Environment Variables** in Vercel Project Settings (do **not** copy `.env` into Git):
   - `APP_ENV` = `production`
   - `DATABASE_URL` = `postgresql+psycopg://postgres.<YOUR_PROJECT_REF>:<URL_ENCODED_PASSWORD>@aws-0-ap-southeast-2.pooler.supabase.com:6543/postgres?sslmode=require` *(Transaction Pooler port `6543`, automatically uses `NullPool` + `prepare_threshold=None`)*
   - `SUPABASE_URL` = `https://<YOUR_PROJECT_REF>.supabase.co`
   - `SUPABASE_ANON_KEY` = `<YOUR_SUPABASE_PUBLISHABLE_OR_ANON_KEY>`
   - `SUPABASE_SERVICE_ROLE_KEY` = `<YOUR_SUPABASE_SECRET_KEY>`
   - `SUPABASE_JWT_SECRET` = `<YOUR_JWT_SECRET_OR_BLANK_IF_USING_JWKS>`
   - `GEMINI_API_KEY` = `<YOUR_GEMINI_API_KEY>`
   - `GEMINI_MODEL` = `gemini-3.8-flash`
   - `EMAIL_PROVIDER` = `smtp`
   - `SMTP_HOST` = `smtp.gmail.com`
   - `SMTP_PORT` = `587`
   - `SMTP_USERNAME` = `<YOUR_GMAIL_ADDRESS>`
   - `SMTP_PASSWORD` = `<YOUR_16_CHAR_GOOGLE_APP_PASSWORD>`
   - `EMAIL_FROM` = `<YOUR_GMAIL_ADDRESS>`
   - `EMAIL_FROM_NAME` = `MediPal`
   - `SMTP_USE_TLS` = `true`
   - `CRON_SECRET` = `<GENERATE_A_LONG_RANDOM_SECRET>`
   - `FRONTEND_URL` = `https://<YOUR_CLOUDFLARE_PROJECT>.pages.dev` *(update right after Step 3)*
   - `CORS_ORIGINS` = `https://<YOUR_CLOUDFLARE_PROJECT>.pages.dev` *(update right after Step 3)*
5. Deploy and verify `https://<YOUR_VERCEL_BACKEND>.vercel.app/api/health` returns `{"status": "ok", ...}`.

---

## Step 3: Deploy Frontend on Cloudflare Pages (Free)

1. Sign in to [dash.cloudflare.com](https://dash.cloudflare.com) -> **Workers & Pages -> Create -> Pages -> Connect to Git**.
2. Select `MiniProject01_SmartMedicineRemainder_01-12-2026`.
3. Configure build settings:
   - **Framework preset:** `Vite` (or `None`)
   - **Root directory:** `frontend`
   - **Build command:** `npm run build`
   - **Build output directory:** `dist`
   - *(Note: `frontend/public/_redirects` is copied into `dist/_redirects` for React Router SPA routing.)*
4. Add **Environment Variables** in Cloudflare Pages (**NO secrets!**):
   - `VITE_API_BASE_URL` = `https://<YOUR_VERCEL_BACKEND>.vercel.app`
   - `VITE_SUPABASE_URL` = `https://<YOUR_PROJECT_REF>.supabase.co`
   - `VITE_SUPABASE_ANON_KEY` = `<YOUR_SUPABASE_PUBLISHABLE_OR_ANON_KEY>`
5. Deploy and copy your public URL (e.g. `https://medipal-xxx.pages.dev`).
6. Go back to **Vercel -> Settings -> Environment Variables**, set `FRONTEND_URL` and `CORS_ORIGINS` to your exact Cloudflare Pages URL, and **Redeploy** Vercel.

---

## Step 4: Configure Supabase Auth URLs & Custom SMTP

In your **Supabase Dashboard**:
1. **Authentication -> URL Configuration:**
   - **Site URL:** `https://<YOUR_CLOUDFLARE_PROJECT>.pages.dev`
   - **Redirect URLs:** add:
     - `https://<YOUR_CLOUDFLARE_PROJECT>.pages.dev/login`
     - `https://<YOUR_CLOUDFLARE_PROJECT>.pages.dev/reset-password`
2. **Authentication -> Notifications -> Email (Custom SMTP):**
   - Enable Custom SMTP with `smtp.gmail.com` (port `587` or `465`), your Gmail address, and your 16-char Google App Password (or Resend SMTP for higher reliability/quotas).

---

## Step 5: Enable Scheduled Reminders via Supabase Cron (`pg_cron` + `pg_net`)

Because Vercel Hobby cannot run a permanent background worker (and limits native Vercel crons to once per day), schedule your reminder check directly from your existing Supabase Free project!

**Run the SQL below manually in Supabase SQL Editor ONLY AFTER your Vercel backend is deployed** (replace `<YOUR_VERCEL_BACKEND>` and `<YOUR_CRON_SECRET>`):

```sql
-- 1. Enable scheduling (pg_catalog) and HTTP (extensions) extensions
CREATE EXTENSION IF NOT EXISTS pg_cron WITH SCHEMA pg_catalog;
CREATE EXTENSION IF NOT EXISTS pg_net WITH SCHEMA extensions;

-- 2. Store secrets securely in Supabase Vault
SELECT vault.create_secret('https://<YOUR_VERCEL_BACKEND>.vercel.app', 'medipal_api_url');
SELECT vault.create_secret('<YOUR_CRON_SECRET>', 'medipal_cron_secret');

-- 3. Trigger /api/cron/process-reminders every 5 minutes (safe & idempotent with pg_try_advisory_xact_lock)
SELECT cron.schedule(
  'medipal-reminder-cycle',
  '*/5 * * * *',
  $$
  SELECT net.http_post(
    url := (SELECT decrypted_secret FROM vault.decrypted_secrets WHERE name = 'medipal_api_url') || '/api/cron/process-reminders',
    headers := jsonb_build_object(
      'Content-Type', 'application/json',
      'Authorization', 'Bearer ' || (SELECT decrypted_secret FROM vault.decrypted_secrets WHERE name = 'medipal_cron_secret')
    ),
    body := '{}'::jsonb
  );
  $$
);
```

To inspect cron runs later in Supabase SQL Editor:
```sql
SELECT * FROM cron.job_run_details ORDER BY start_time DESC LIMIT 10;
SELECT * FROM net._http_response ORDER BY created DESC LIMIT 10;
```

---

## Step 6: Post-Deployment Verification Checklist

1. `GET https://<YOUR_VERCEL_BACKEND>.vercel.app/api/health` -> returns `{"status":"ok"}`.
2. Open `https://<YOUR_CLOUDFLARE_PROJECT>.pages.dev` -> Landing Page loads, refresh `/login` and `/register` (verifies `_redirects`).
3. Register / sign in -> verify Supabase Auth, medicines CRUD, reminders, and Gemini AI Assistant.
4. Call `POST https://<YOUR_VERCEL_BACKEND>.vercel.app/api/notifications/send-email` (authenticated) to verify outbound Gmail SMTP on port `587` from Vercel's serverless runtime. (If Vercel's shared IP faces Gmail throttling, switch `SMTP_HOST` / `EMAIL_PROVIDER` to Resend's HTTP API.)
5. Verify `/api/cron/process-reminders` returns `{"status":"ok","stats":{...}}` when triggered with `Authorization: Bearer <CRON_SECRET>`.
