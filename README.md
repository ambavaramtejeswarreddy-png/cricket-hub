# Cricket Hub

A Flask cricket portal starter with account registration/login, profile preferences, admin user listing and a real cricket-data API adapter.

## Requirements
- Python 3.10+
- A CricAPI API key (free-plan availability, quotas and competition coverage depend on provider terms).

## Run locally (Windows PowerShell)
```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env and set SECRET_KEY, CRICKET_API_KEY, ADMIN_EMAIL and ADMIN_PASSWORD
python app.py
```
Open http://127.0.0.1:5000

## API notes
This project calls CricAPI v1 `currentMatches` and `match_info`. It does not generate sample scores. If the key is absent, quota is exhausted, or the provider does not cover a competition, the interface explains that data is unavailable. Confirm the provider's current free plan, endpoints, rate limits, and commercial terms before deployment.

## Admin account
Set `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `.env` before the first run. The admin account is created during database initialization if it does not already exist. Use a unique strong password. Do not commit `.env`.

## Deployment
Set environment variables in your hosting dashboard. Use `gunicorn app:app`. Persistent SQLite storage requires a persistent disk; otherwise use managed PostgreSQL for production. Set `FLASK_DEBUG=false` and a long random `SECRET_KEY`.


## Free-plan request protection
The app caches each provider response in process memory for 15 minutes by default (`CRICKET_CACHE_SECONDS=900`). The live page refreshes at the same interval to avoid burning through the provider's free daily request quota. A free plan may return delayed rather than second-by-second data. Multiple server workers each maintain their own cache; use one worker for this starter or move caching to Redis for a multi-worker deployment.
