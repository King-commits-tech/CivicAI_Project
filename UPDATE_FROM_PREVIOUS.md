# Upgrade your already working CivicAI safely (Windows)

1. Stop Django and the worker with Ctrl+C. Keep the original working folder and a full backup. Extract this ZIP in a **different** directory, e.g. `CivicAI_Upgrade`.
2. Copy your existing `django.sqlite3` and `private_media` directory (if present) from the old project into the new `CivicAI` folder. If the old app used `CIVICAI_DATA_DIR`, use its actual directory instead. Never overwrite your original database. Keep `.env`/environment settings private; do not copy a virtual environment. This ZIP contains no user data.
3. Open the new CivicAI folder in VS Code and run each command:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py backup_local ..\backups
python manage.py migrate
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py collectstatic --noinput
python manage.py test operations
```

On your private development machine only, set the following before starting the server so the verification code appears in the local server terminal. Do not enable console mail on a public deployment.

```powershell
$env:EMAIL_BACKEND='django.core.mail.backends.console.EmailBackend'
python manage.py runserver 127.0.0.1:9000 --noreload
```

Open http://127.0.0.1:9000/ in an Incognito window. New registrations require consent and email OTP; for existing accounts with unknown verification status the old password login remains usable. Real SMTP configuration is required on production. Use a separate terminal for `python manage.py run_worker` if testing scheduling. Do not replace the old folder until the new tests and manual workflow pass.

Admin: `/staff/settings` to set routing/SLA and review privacy requests; `/staff/progress/<ID>` from the tracking page to record work or correct classification. Citizen: `/my` search/pagination, `/privacy` data export and erasure request, appeal from a rejected complaint. The backup command can restore into a new directory using `python manage.py restore_local PATH_TO_BACKUP PATH_TO_NEW_DIRECTORY`; stop all processes first and set `CIVICAI_DATA_DIR` to the restored directory only after checking it.

This is a new candidate, not a production-certified release. The 8 earlier tests passed on your local machine before this upgrade; the new test suite must be rerun.
