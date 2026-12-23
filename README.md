# CivicAI V4 — Django production candidate (verification pending)
Speak or type a civic problem in Hindi, English or Hinglish. CivicAI suggests a department and priority, records a tracking ID, and monitors example deadlines. Student project only; not an official government service.

## Quick start (Windows, Python 3.11 or 3.12)
Extract this ZIP and open its `CivicAI` folder in VS Code. In PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test operations
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```
Open http://127.0.0.1:8000. New registrations require email verification. Existing local accounts are preserved. For demo only, before migrating a fresh empty database, set `$env:DEMO_MODE='true'`; after migrating run `python manage.py seed_demo`. Never expose seeded credentials publicly. For local email testing use `$env:EMAIL_BACKEND='django.core.mail.backends.console.EmailBackend'` **only on a private development machine**; this prints OTPs in the local console. Otherwise configure real SMTP before using staff MFA, citizen OTP or password recovery. Default development locmem email is suitable for automated tests only.

In a second terminal, with the same environment and virtualenv, run `python manage.py run_worker` for deadlines and email queue. Run only one worker. Staff creation: `python manage.py create_staff admin@example.com --name Administrator` (interactive password); for non-demo staff login, configure SMTP. Set `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend` as environment variables. `.env.example` is a reference, not automatically loaded.

## Docker / PostgreSQL
`docker compose up --build` starts a local PostgreSQL + Django + worker configuration. This is not HTTPS production. Production should use a persistent PostgreSQL instance and private media storage. Set `DATABASE_URL`, `SECRET_KEY`, `DJANGO_DEBUG=0`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, SMTP credentials; `TRUST_PROXY=1` only behind a trusted proxy. See `docs/DEPLOYMENT.md`.

## Legacy data
Keep a separate backup of `civicai.db`. In a new empty Django database, run `python manage.py migrate`, then `python manage.py import_legacy /path/to/civicai.db`. This attempts to preserve original IDs and fields without changing the source. Legacy password hashes unsupported by Django require email password recovery. Verify counts and records before switching. Do not run on a nonempty target.

## Optional features
- `/wizard`: photos, GPS, map pin and typed address; Leaflet CDN and OSM tiles require network. Browser voice and GPS need supported browsers/HTTPS or localhost.
- `/staff/map`: scoped complaint map; `/receipt/<id>.pdf`: downloadable private PDF receipt; existing HTML report supports print.
- Offline draft: local text/area storage with explicit review on reconnection (not full background sync; no photo caching).
- Telegram: set `TELEGRAM_BOT_TOKEN`, `PUBLIC_BASE_URL` and run `python manage.py telegram_bot`. Advisory categorization and website handoff only, not external complaint tracking or submission.
- `/api/v1/token`, `/api/v1/token/refresh`, `/api/v1/token/revoke`: token exchange from verified session, rotation, and revoke; session-specific draft/chat/submit remain session-only.
- Existing scorecards and hotspot rules are retained; they are heuristic, not verified predictions. All service deadlines and officer names are illustrative.

## Architecture
Browser HTML/CSS/JS → Django routes/session/CSRF → AI + complaint services → Django-managed SQLite/PostgreSQL tables; worker → reminders/escalations/email. Existing business queries use parameterized Django connection SQL while new features use ORM. No Flask runtime dependency.

## Release status
Read `MIGRATION_PROGRESS.md` and `docs/FINAL_STATUS.md`. Django dependency installation was blocked in the editing environment; Django checks, database migrations, browser tests, Docker and live deployment have not run successfully here. Do not deploy publicly with personal data before runtime/security verification.
