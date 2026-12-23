# Phase 0–17 release evidence
Status: PARTIALLY COMPLETE — BLOCKED. This increment is a real source modification, not a verified release. Both supplied prompts are the target; latest instruction allows frontend adjustments.

| Phase | Implementation / limitation |
|---|---|
| 0 | Existing deployment candidate extracted and inspected; original ZIP unchanged. |
| 1 | Django settings, migration files, URLs, requirements, database connections. Runtime blocked. |
| 2 | Existing Jinja HTML/CSS/JS retained; added map, evidence, offline UI, Hindi primary call-to-action. Full localization and Bootstrap redesign not done. |
| 3 | Django models/migrations for legacy tables, private evidence and delivery records; PostgreSQL config; read-only import. Legacy SQL retained via Django cursor. FK normalization, real import and PostgreSQL verification pending. |
| 4 | Existing session + citizen OTP; added staff MFA, OTP recovery, API token exchange/rotation/revocation. Registration verification, 6-role hierarchy, Django-native groups/object permissions and full token invalidation pending. |
| 5 | Existing complaint lifecycle + evidence, idempotency key, private PDF receipt. Full search pagination, appeal, progress substeps and structured master data pending. |
| 6 | Existing multilingual hybrid classifier and severity; added uncertain-case triage, token-boundary tests and thread-isolated similarity vectorizer. External evaluation, model persistence, officer corrections/retrain, full GPS radius matching pending. |
| 7 | Existing chatbot; fixed tracking ownership, privacy-filtered similar IDs; optional Telegram advisory handoff. Full channel submission/voice notes not implemented. |
| 8 | Existing browser speech recognition and TTS retained; browser tests pending. |
| 9 | Existing routing with triage fallback. DB-managed department/jurisdiction rules and reassignment pending. |
| 10 | Existing reminders, extension and escalation; transactional serialization; worker. Worker and race tests pending; external CM Helpdesk explicitly not connected. |
| 11 | In-app records retained; worker email delivery records and retry cap added. Provider tests and staff email routing pending. |
| 12 | Existing dashboards, aggregate transparency, scorecards, hotspot alerts, scoped map. Full dashboards and configurable performance reporting pending. |
| 13 | Image validation and re-encoding, scoped files, CSRF, JWT, session version, staff verification. Security review, full privacy workflows, immutable audit, dependency audit and MFA concurrency verification pending. |
| 14 | Existing responsive styles and accessibility controls; PWA offline shell and reviewed text/area draft. Full IndexedDB/photos sync and performance/browser audits pending. |
| 15 | Django test source added; static and standalone AI checks performed. Runtime, E2E, coverage and browser checks blocked. |
| 16 | PostgreSQL Docker Compose, worker, GitHub Actions matrix, deployment guide. No Docker or hosting verification. |
| 17 | ZIP delivery, README, status report. Production completion criteria not met. |

No phase requiring runtime testing is marked complete. Scope conflicts: Django replaces Flask; SQLite local / PostgreSQL production, not MySQL; newest instruction permits frontend changes. The original synopsis PDF was not supplied here; no claim of full synopsis traceability.

## Increment 2 — post-local-debug upgrade
Previous user's machine: migrations, 8/8 tests, home rendering and registration field fix reported successful. This archive includes the three reported fixes (TestCase, Jinja JSON encoder/string filter, missing QueryDict defaults). New runtime changes have not been verified with Django in the editing environment.

| Phase | Increment evidence / remaining scope |
|---|---|
| 0 | Original candidate archive retained; upgrade in separate directory; copy database/media only after backup. |
| 1–2 | Jinja compatibility fixes, new accessible HTML forms and navigation. Full localization and browser testing still pending. |
| 3 | Two additive Django migrations for routing overrides, correction records, privacy requests, registration verification and consent. Full ORM normalization/PostgreSQL execution still pending. |
| 4 | New citizen registration requires email verification and consent; existing unknown-verification accounts remain usable. Full six-role hierarchy/OTP-only registration and staff permissions pending. |
| 5 | Citizen and staff search pagination, rejection appeals and progress entries in existing complaint timeline. Full location master data, video and workflow coverage pending. |
| 6 | Reproducible stratified evaluation with ML/lexicon/hybrid, confusion matrix, per-class and per-language metrics; correction records; nearby candidate flag. Full retraining/persistence and external quality validation pending. |
| 7–8 | Existing chatbot/voice retained; no full Telegram submission or voice-note support added. |
| 9 | Admin category routing and SLA overrides integrated into existing AI service; audited reassignment. Full ward/jurisdiction master data pending. |
| 10–11 | Appeal and progress events connected to existing escalation and notifications. Existing worker retained; delivery and race tests pending. |
| 12 | Staff settings/progress UI, paginated queues, privacy review and existing scorecards. Hotspots explicitly heuristic. |
| 13 | Consent, personal data export, erasure review request (not actual erasure), backup and restore commands. Security review and immutable history enforcement pending. |
| 14 | Existing offline shell/draft retained. Full photo synchronization, browser/a11y/load measurements pending. |
| 15 | Six new Django tests; Python/Jinja/JS syntax checks and standalone AI evaluation executed. New Django tests blocked here. |
| 16 | Existing deployment setup retained. Backup/restore guide added. Live deployment, production secrets, PostgreSQL and SMTP need verification. |
| 17 | Updated archive and data-preserving upgrade guide; status remains PARTIALLY COMPLETE — BLOCKED. |
