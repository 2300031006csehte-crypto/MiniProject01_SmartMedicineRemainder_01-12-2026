# MediPal Email Setup Guide (Mailpit Local Testing & Resend Production SMTP)

## 1. Architecture Overview

MediPal uses two email pathways so both **authentication emails** and **medication reminder emails** work reliably in local testing and production:

1. **Supabase Auth Emails** (Signup verification, Email OTP, Resend verification, Password reset):
   - Sent directly by **Supabase Auth (GoTrue)**.
   - **Local Development:** `npx supabase start` automatically routes all local Supabase Auth emails to Supabase CLI's built-in **Mailpit** container (`http://127.0.0.1:54324`), ignoring any external SMTP credentials so real users are never emailed and quotas are never consumed.
   - **Production:** Hosted Supabase Auth sends emails via **Resend SMTP** (`smtp.resend.com`), configured in the Supabase Dashboard.

2. **Application Reminder & Caregiver Alert Emails** (Due dose alerts, Missed dose alerts, Caregiver notifications):
   - Sent by the **FastAPI backend / APScheduler worker** via [`backend/app/utils/email.py`](backend/app/utils/email.py).
   - **Local Development:** Routes to local Mailpit (`127.0.0.1:54325` for Supabase's Mailpit, or `127.0.0.1:1025` / `mailpit:1025` for standalone Docker Compose Mailpit).
   - **Production:** Routes via **Resend SMTP** (`smtp.resend.com`, port `465` SSL or `587` STARTTLS) using environment variables in Render.

---

## 2. Prerequisites

- **Docker Desktop** (running Linux containers engine) and **Docker Compose** (`docker compose version`)
- **Node.js 22+** and **npm** (Supabase CLI v3.4.0 is installed locally in root `package.json`)
- **Python 3.12+** with `backend/.venv`
- For production: a **Resend** account with a verified sending domain, plus your **Supabase**, **Render**, and **Vercel** projects

---

## 3. Docker & Mailpit Setup

### Why We Avoid Duplicate Email Services
Supabase CLI v3.4.0 (`npx supabase start`) natively includes **Mailpit** (replacing legacy Inbucket) inside its local Docker stack (`local_smtp` in [`supabase/config.jsonc`](supabase/config.jsonc)).
- **Do not** run two Mailpit containers on the same ports.
- When using `npx supabase start`, use Supabase's built-in Mailpit (`54324` Web UI, `54325` SMTP).
- Our [`docker-compose.yml`](docker-compose.yml) defines:
  - `backend`, `worker`, and `frontend` services on the `medipal-net` bridge network (with `host.docker.internal` enabled so containers reach local Supabase on `host.docker.internal:54321`/`54322` and Mailpit on `host.docker.internal:54325`).
  - An optional `mailpit` service (`axllent/mailpit:latest`) under `profiles: ["standalone-mailpit"]` on ports `8025` (Web UI) and `1025` (SMTP) for testing backend SMTP independently without `supabase start`.

### Commands
- Start local Supabase (includes Postgres, Auth, Studio, and **Mailpit**):
  ```powershell
  npx supabase start
  ```
- Inspect local Supabase keys and URLs:
  ```powershell
  npx supabase status
  ```
- Start MediPal app containers alongside local Supabase (without duplicate Mailpit):
  ```powershell
  docker compose up --build
  ```
- Or start standalone Mailpit + app containers without `supabase start`:
  ```powershell
  docker compose --profile standalone-mailpit up --build
  ```

---

## 4. Supabase Local Configuration

[`supabase/config.jsonc`](supabase/config.jsonc) is configured for MediPal local testing:
- `"local_smtp"`:
  - `"enabled": true`
  - `"port": 54324` (Mailpit Web UI)
  - `"smtp_port": 54325` (SMTP port exposed for backend/worker local testing)
  - `"admin_email": "noreply@medipal.local"`
  - `"sender_name": "MediPal Local"`
- `"auth"`:
  - `"site_url": "http://localhost:5173"`
  - `"additional_redirect_urls"`: `http://localhost:5173/login`, `http://localhost:5173/reset-password`, `http://127.0.0.1:5173/login`, `http://127.0.0.1:54321`
  - `"email.enable_confirmations": true` (so registration triggers confirmation emails to Mailpit)
  - `"email.otp_length": 6`

> **Important:** Do **not** overwrite your hosted Supabase credentials when testing locally. Keep separate local vs. hosted sections as documented in [`backend/.env.example`](backend/.env.example) and [`frontend/.env.example`](frontend/.env.example), or maintain backup `.env.local` / `.env.production` files outside Git.

---

## 5. Accessing the Mailpit Web Inbox

- **With `npx supabase start`:** Open **http://127.0.0.1:54324** (or `http://localhost:54324`)
- **With `docker compose --profile standalone-mailpit up`:** Open **http://localhost:8025**

Every captured email appears immediately in the Mailpit inbox with clickable links and OTP codes.

---

## 6. Testing Signup, Email Verification, OTP & Resend Workflows

1. Start local Supabase (`npx supabase start`), point `backend/.env` and `frontend/.env` to the local URLs/keys printed by `npx supabase status`, and run the backend + frontend.
2. **User Registration & Email Verification:**
   - Open `http://localhost:5173/register` and create a Patient or Caregiver account.
   - Check Mailpit (`http://127.0.0.1:54324`) for the **Confirm your signup** email.
   - Click the verification link — it verifies the user and redirects to `http://localhost:5173/login`.
3. **Resend Verification Email:**
   - Immediately after registering (or on `http://localhost:5173/login`), click **Resend Email** / **Need a new verification email? Resend**.
   - Confirm a fresh confirmation email appears in Mailpit.
4. **Email OTP Delivery & Verification:**
   - On `http://localhost:5173/login`, switch to the **Email OTP** tab, enter your registered email, and click **Send Email OTP**.
   - Open the OTP email in Mailpit, copy the 6-digit code, enter it in MediPal, and click **Verify OTP & Sign In**.
5. **Backend Reminder Email Check:**
   - Sign in, open **Alerts** (`/notifications`), and trigger a test notification (`POST /api/notifications/test` with `send_email: true`) to verify backend SMTP delivery to Mailpit (`127.0.0.1:54325`).

---

## 7. Testing Password Reset

1. Open `http://localhost:5173/forgot-password`, enter a registered email, and click **Send Reset Link**.
2. Open Mailpit (`http://127.0.0.1:54324`) and click the **Reset Password** link in the captured email.
3. The link redirects to `http://localhost:5173/reset-password` with a Supabase recovery token/code.
4. Enter and confirm a new password — `ResetPasswordPage` updates the password via Supabase Auth and redirects back to `/login`.

---

## 8. Resend Account & Domain Setup (Production)

1. Create an account at [resend.com](https://resend.com).
2. Go to **Domains -> Add Domain** and enter your domain (recommended subdomain: `mail.yourdomain.com` or `yourdomain.com`).
3. Add the **SPF**, **DKIM**, and **DMARC** DNS records provided by Resend in your DNS provider (Cloudflare, Namecheap, Route53, etc.).
4. Wait until Resend shows **Verified** for your domain (free sandbox `onboarding@resend.dev` only delivers to your own Resend account email and must not be used for real users).
5. Go to **API Keys -> Create API Key** with **Sending access** permission and copy the key (`re_...`). Store it **only** in secret environment variables / Supabase Dashboard — never commit it.

---

## 9. Production SMTP Configuration (Hosted Supabase Dashboard)

1. Open your hosted project in the [Supabase Dashboard](https://supabase.com/dashboard).
2. Navigate to **Authentication -> Notifications -> Email** (or **Project Settings -> Authentication -> SMTP Settings**) and enable **Custom SMTP**:
   - **Host:** `smtp.resend.com`
   - **Port number:** `465` (SSL) or `587` (STARTTLS)
   - **Username:** `resend`
   - **Password:** `<YOUR_RESEND_API_KEY>`
   - **Sender email:** `noreply@yourdomain.com` (must match your verified Resend domain)
   - **Sender name:** `MediPal`
   - **Minimum interval per user:** e.g. `60` seconds
3. Configure **Authentication -> URL Configuration**:
   - **Site URL:** `https://your-medipal-app.vercel.app`
   - **Redirect URLs (allow-list):**
     - `https://your-medipal-app.vercel.app`
     - `https://your-medipal-app.vercel.app/login`
     - `https://your-medipal-app.vercel.app/reset-password`
4. **Rate Limits & Quotas:**
   - Resend's free tier has daily/monthly sending caps (e.g. 100 emails/day, 3,000 emails/month) and per-second rate limits.
   - Configure **Authentication -> Rate Limits** in Supabase thoughtfully (default custom SMTP email limit can be tuned based on your Resend plan) so abuse cannot exhaust your quota.

---

## 10. Deployment Environment Variables

### Backend API & Reminder Worker (Render)
Set these in Render Environment Variables (never commit to Git):
- `DATABASE_URL` = Hosted Supabase IPv4 Session Pooler URI (`?sslmode=require`)
- `SUPABASE_URL` = `https://<YOUR_PROJECT_REF>.supabase.co`
- `SUPABASE_ANON_KEY` = `<YOUR_SUPABASE_PUBLISHABLE_OR_ANON_KEY>`
- `SUPABASE_SERVICE_ROLE_KEY` = `<YOUR_SUPABASE_SECRET_KEY>`
- `SUPABASE_JWT_SECRET` = `<YOUR_JWT_SECRET_OR_BLANK_FOR_JWKS>`
- `FRONTEND_URL` = `https://your-medipal-app.vercel.app`
- `CORS_ORIGINS` = `https://your-medipal-app.vercel.app`
- `EMAIL_PROVIDER` = `smtp`
- `SMTP_HOST` = `smtp.resend.com`
- `SMTP_PORT` = `465`
- `SMTP_USERNAME` = `resend`
- `SMTP_PASSWORD` = `<YOUR_RESEND_API_KEY>`
- `SMTP_FROM_EMAIL` = `MediPal <noreply@yourdomain.com>`
- `SMTP_USE_TLS` = `true`
- `GEMINI_API_KEY` = `<YOUR_GEMINI_API_KEY>`

### Frontend (Vercel)
Set ONLY public variables in Vercel:
- `VITE_API_BASE_URL` = `https://your-medipal-api.onrender.com`
- `VITE_SUPABASE_URL` = `https://<YOUR_PROJECT_REF>.supabase.co`
- `VITE_SUPABASE_ANON_KEY` = `<YOUR_SUPABASE_PUBLISHABLE_OR_ANON_KEY>`

---

## 11. Troubleshooting Common Errors

- **Docker Engine returns `500 Internal Server Error` on `dockerDesktopLinuxEngine`:**
  - Start or restart **Docker Desktop** on Windows and wait until the Linux engine status is green (`Running`), then re-run `docker info` or `npx supabase start`.
- **Port conflict on `54324` / `54325`:**
  - `npx supabase start` already launches its own Mailpit container on `54324`/`54325`. Do not run a second Mailpit on those ports; use `docker compose up` without `--profile standalone-mailpit`, or use standalone Mailpit on `8025`/`1025`.
- **Verification or Reset Password link redirects to `localhost:3000` instead of `localhost:5173` or Vercel:**
  - Check `site_url` and `additional_redirect_urls` in [`supabase/config.jsonc`](supabase/config.jsonc) (local) and **Authentication -> URL Configuration** in the Supabase Dashboard (production), plus `FRONTEND_URL` in `backend/.env`.
- **Resend rejects sender address (`403` / `550` SMTP error):**
  - Verify your sending domain's SPF/DKIM records in Resend and ensure `SMTP_FROM_EMAIL` uses that exact verified domain.
- **Rate limit exceeded during signup/OTP testing:**
  - Locally, `supabase/config.jsonc` sets `auth.rate_limit.email_sent = 30` and `max_frequency = "1s"`. In production, respect Supabase Auth rate limits and Resend tier quotas.
