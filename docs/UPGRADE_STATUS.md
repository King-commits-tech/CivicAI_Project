# CivicAI v4 — partial upgrade
Original prototype retained; not a production-ready release. The separate approved synopsis PDF was not supplied. Master prompt was used as the requirements source.

Implemented in source: three-step bilingual wizard, voice/read-aloud, GPS/manual address, coordinate storage, aggregate public transparency, CSRF, restricted tracking/report access, safer IDs, token-boundary matching, feedback validation, basic transition checks, localhost binding, demo-only timewarp, health endpoint, SQLite WAL. Existing escalation and classifier retained. Insecure password reset disabled rather than replaced.

Not completed: email OTP and secure reset, SMTP delivery, full translations, map pin/geocoding/master data, photos, SQLAlchemy/Alembic/MySQL, JWT, offline PWA, server drafts, atomic transitions and scheduler, full privacy controls, organization profiles, model evaluation/retraining, full admin tooling, PDF receipts, Docker/CI, showcase assets and all quality gates. Existing SMS/email/CM forwarding are simulations. Do not deploy publicly.

Verification: Python compileall passed. Flask runtime test blocked by missing Flask in execution environment. Browser, Windows, security, performance and end-to-end tests not verified. No accuracy or performance numbers claimed.

Run locally: extract, open CivicAI, run RUN_WINDOWS.bat (installs requirements and enables demo mode). Demo citizen citizen@demo.com / demo123. Admin admin@civicai.gov / admin123. These are local synthetic demo identities, not government accounts.
