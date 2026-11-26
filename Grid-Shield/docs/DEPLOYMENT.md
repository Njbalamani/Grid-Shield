# GridShield deployment guide

This guide covers three deployment modes:

1. **Local development** — SQLite, no external services, simulation mode.
2. **Docker Compose** — web, celery, redis, postgres and mosquitto on one host.
3. **Production** — managed PostgreSQL, Redis, reverse proxy, TLS, Gunicorn and hardened settings.

GridShield is monitoring-only. Never connect a deployment to a control path, and keep live MQTT disabled unless explicitly required and reviewed.

---

## 1. Local development deployment

### Prerequisites

- Python 3.12
- A writable project directory
- No database server, broker or Redis required for simulation-only use

### Windows PowerShell

```powershell
Set-Location "C:\Users\bmani\OneDrive\Desktop\MY PROJECTS\Grid-Shield\Grid-Shield"
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python datasets/generate_synthetic_data.py
python manage.py seed_demo
python manage.py collectstatic --noinput
python manage.py test
python manage.py runserver
```

If activation is blocked, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` once in the terminal.

### macOS / Linux

```bash
cd /path/to/Grid-Shield/Grid-Shield
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
${EDITOR:-nano} .env
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python datasets/generate_synthetic_data.py
python manage.py seed_demo
python manage.py collectstatic --noinput
python manage.py test
python manage.py runserver
```

### Environment for local use

```dotenv
GRIDSHIELD_SECRET_KEY=local-only-random-value
GRIDSHIELD_DEBUG=true
GRIDSHIELD_ALLOWED_HOSTS=localhost,127.0.0.1,testserver
GRIDSHIELD_MODE=simulation
GRIDSHIELD_ENABLE_MQTT=false
GRIDSHIELD_DB_ENGINE=django.db.backends.sqlite3
GRIDSHIELD_DB_NAME=db.sqlite3
GRIDSHIELD_CELERY_TASK_ALWAYS_EAGER=true
```

Celery is optional locally: API endpoints call services directly. `GRIDSHIELD_CELERY_TASK_ALWAYS_EAGER=true` makes any task invocation run inline.

### Verification

```powershell
python manage.py check
python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/health/').read().decode())"
```

Expected health response contains `"status": "ok"`, `"mode": "simulation"` and `"mqtt_live_enabled": false`. Sign in at `/login/` and open `/dashboard/`.

To stop the server press `Ctrl+C`. To reset the demo environment, run `python manage.py seed_demo --force`.

---

## 2. Docker Compose deployment

The included stack provides five services with health checks and persistent volumes:

| Service | Image / build | Purpose | Health check |
| --- | --- | --- | --- |
| `web` | `Dockerfile` | Gunicorn, WhiteNoise, migrations, REST API and dashboard | Python request to `/health/` |
| `celery` | `Dockerfile` | Background simulation and analysis tasks | `celery inspect ping` |
| `redis` | `redis:7-alpine` | Celery broker and results, append-only persistence | `redis-cli ping` |
| `postgres` | `postgres:16-alpine` | Primary database | `pg_isready` |
| `mosquitto` | `eclipse-mosquitto:2` | Local simulated MQTT broker, subscribe-only client | `mosquitto_sub` on `$SYS/#` |

### Steps

```bash
cp .env.example .env
```

Edit `.env` at minimum:

```dotenv
GRIDSHIELD_SECRET_KEY=<long-random-value>
GRIDSHIELD_DEBUG=false
GRIDSHIELD_ALLOWED_HOSTS=localhost,127.0.0.1
GRIDSHIELD_DB_NAME=gridshield
GRIDSHIELD_DB_USER=gridshield
GRIDSHIELD_DB_PASSWORD=<strong-password>
GRIDSHIELD_ENABLE_MQTT=false
```

Compose overrides `GRIDSHIELD_DB_ENGINE`, `GRIDSHIELD_DB_HOST`, `GRIDSHIELD_DB_PORT`, `GRIDSHIELD_MQTT_BROKER_HOST`, `GRIDSHIELD_CELERY_BROKER_URL` and `GRIDSHIELD_CELERY_RESULT_BACKEND` with container service names. `GRIDSHIELD_DB_PASSWORD` must be set in `.env`; Compose refuses to start without it. No production secret is baked into the image.

```bash
docker compose config
docker compose up -d --build
docker compose ps
docker compose logs -f web celery
```

Migrations run automatically when `web` starts. Populate the demo environment:

```bash
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py seed_demo
docker compose exec web python manage.py collectstatic --noinput
```

Verify:

```bash
docker compose exec web python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/health/').read().decode())"
curl http://localhost:8000/health/
```

Open <http://localhost:8000/>.

### Volumes and persistence

| Volume | Mounted at | Contents |
| --- | --- | --- |
| `postgres-data` | `/var/lib/postgresql/data` | Database |
| `redis-data` | `/data` | Redis append-only file |
| `mosquitto-data` | `/mosquitto/data` | Broker persistence |
| `mosquitto-log` | `/mosquitto/log` | Broker logs |
| `static-data` | `/app/staticfiles` | Collected static files |
| `model-data` | `/app/datasets/models` | Trained classifier artifacts |

Removing volumes deletes data. Back up `postgres-data` and, if needed, `model-data` before `docker compose down -v`.

### MQTT in Docker

The bundled `docker/mosquitto/mosquitto.conf` permits anonymous clients for the local simulated broker only; do not expose port 1883 publicly. Enable the read-only listener explicitly:

```bash
docker compose exec web python -c "from apps.core.models import Organization; print([(o.pk, o.slug) for o in Organization.objects.all()])"
```

Set `GRIDSHIELD_ENABLE_MQTT=true` in `.env`, then recreate the services and run the listener as a separate process:

```bash
docker compose up -d web celery
docker compose exec web python manage.py mqtt_listen --organization 1
```

The listener only subscribes to the allow-listed topics. It never publishes or sends control commands.

### Background tasks

Call shared tasks with an organization ID:

```bash
docker compose exec web python manage.py shell -c "from apps.sensors.tasks import analyze_sensor_data_task; print(analyze_sensor_data_task.delay(1))"
```

Monitor with `docker compose logs -f celery` and `docker compose exec redis redis-cli info stats`.

### Common Compose operations

```bash
docker compose down
docker compose up -d
docker compose restart web celery
docker compose exec web python manage.py migrate
docker compose exec web python manage.py check
```

---

## 3. Production deployment

Production should use PostgreSQL, Redis, Gunicorn, TLS termination and strict environment settings. The Dockerfile runs as the non-root `gridshield` user and exposes port 8000 only to the proxy network.

### Infrastructure checklist

- PostgreSQL database with strong credentials, SSL (`GRIDSHIELD_DB_SSLMODE=require`) and automated backups.
- Redis instance on a private network, with authentication or network ACLs.
- Reverse proxy (nginx or equivalent) terminating TLS and forwarding `X-Forwarded-Proto: https`.
- Gunicorn behind the proxy; scale with `--workers` based on CPU and memory.
- Celery worker(s) on the same private network; separate queues if analysis volume grows.
- Centralized logs from Gunicorn, Celery and Django (`GRIDSHIELD_LOG_LEVEL`).
- No public Mosquitto listener; if live telemetry is required, use a broker with TLS and per-client ACLs.

### Environment

```dotenv
GRIDSHIELD_SECRET_KEY=<unique-secret-from-secret-manager>
GRIDSHIELD_DEBUG=false
GRIDSHIELD_ALLOWED_HOSTS=gridshield.example.invalid
GRIDSHIELD_MODE=simulation
GRIDSHIELD_ENABLE_MQTT=false
GRIDSHIELD_DB_ENGINE=django.db.backends.postgresql
GRIDSHIELD_DB_NAME=gridshield
GRIDSHIELD_DB_USER=gridshield
GRIDSHIELD_DB_PASSWORD=<strong-password>
GRIDSHIELD_DB_HOST=<database-host>
GRIDSHIELD_DB_PORT=5432
GRIDSHIELD_DB_SSLMODE=require
GRIDSHIELD_DB_CONN_MAX_AGE=60
GRIDSHIELD_CELERY_BROKER_URL=redis://<redis-host>:6379/0
GRIDSHIELD_CELERY_RESULT_BACKEND=redis://<redis-host>:6379/1
GRIDSHIELD_MQTT_TOPICS=gridshield/+/telemetry,gridshield/+/status,gridshield/+/events
GRIDSHIELD_MAX_UPLOAD_MB=5
GRIDSHIELD_SENSOR_WINDOW=8
GRIDSHIELD_TOKEN_THROTTLE_RATE=20/min
GRIDSHIELD_ANALYSIS_THROTTLE_RATE=10/min
GRIDSHIELD_LOG_LEVEL=INFO
```

With `DEBUG=false`, Django enables `SECURE_SSL_REDIRECT`, secure session and CSRF cookies, HSTS (one year, subdomains and preload) and `X_FRAME_OPTIONS=DENY`.

### Build and start

```bash
docker build -t gridshield:2026.1 .
docker run --rm gridshield:2026.1 python manage.py check
docker run --rm --env-file .env gridshield:2026.1 python manage.py migrate --noinput
docker run --rm --env-file .env gridshield:2026.1 python manage.py collectstatic --noinput
```

Run the application and worker as separate containers with the same image and environment file:

```bash
docker run -d --name gridshield-web --env-file .env -p 8000:8000 \
  gridshield:2026.1 gunicorn gridshield.wsgi:application --bind 0.0.0.0:8000 --workers 4 --timeout 120 --access-logfile - --error-logfile -

docker run -d --name gridshield-worker --env-file .env \
  gridshield:2026.1 celery -A gridshield worker --loglevel=info --concurrency=2
```

Wire `/health/` into the load balancer health check. Populate initial data with `docker run --rm --env-file .env gridshield:2026.1 python manage.py seed_demo` if a demo environment is intended; skip it for a clean operational database.

### Security hardening

- Store secrets outside the repository; never commit `.env`. `.gitignore` excludes it.
- Restrict write endpoints at the edge with rate limiting and authenticated access.
- Review organization resolution: ingestion endpoints honor an explicit `organization` identifier. Enforce strict tenant membership in a deployment-specific authorization layer if multiple tenants share an instance.
- Keep `GRIDSHIELD_ENABLE_MQTT=false` unless read-only monitoring is needed. When enabled, use TLS credentials, a minimal topic allow-list and broker ACLs that deny publish to the GridShield client.
- Treat findings, detections, incidents, reports and `AuditLog` as security records: restrict reads, set retention and monitor changes.
- Keep the demo datasets out of production databases; they are for evaluation only.
- Pin dependencies or use hashes in high-assurance environments and patch the base image regularly.

### Backup and restore

```bash
pg_dump -h <database-host> -U gridshield -Fc gridshield > gridshield-backup.dump
pg_restore -h <database-host> -U gridshield -d gridshield gridshield-backup.dump
```

Archive `datasets/models/` if you want to avoid retraining after a restore. After restore, verify with `python manage.py check`, `python manage.py migrate` and `GET /health/`.

### Upgrade and rollback

1. Back up the database and model artifacts.
2. Build the new image, run `python manage.py check` and `python manage.py migrate --noinput`.
3. Restart web and Celery workers one at a time, checking `/health/` and worker logs.
4. Roll back by restarting the previous image tag and restoring the database backup if migrations were applied and are incompatible.

Schema migrations are additive in this project; review `apps/*/migrations/` before upgrading across multiple releases.

---

## Post-deployment smoke test

Run these from any environment with a token for an `analyst` or `admin` user:

```bash
TOKEN=$(curl -s -X POST http://<host>/api/accounts/token/ \
  -H 'Content-Type: application/json' \
  -d '{"username":"analyst1","password":"your-password"}' | python -c 'import json,sys; print(json.load(sys.stdin)["token"])')

curl -H "Authorization: Token $TOKEN" http://<host>/api/accounts/me/
curl -H "Authorization: Token $TOKEN" http://<host>/api/assets/assets/summary/
curl -H "Authorization: Token $TOKEN" http://<host>/api/assets/assets/graph/
curl -X POST -H "Authorization: Token $TOKEN" -H 'Content-Type: application/json' \
  -d '{"organization":1}' http://<host>/api/ai/analyze/
curl -X POST -H "Authorization: Token $TOKEN" -H 'Content-Type: application/json' \
  -d '{"title":"Deployment smoke report","kind":"overview","format":"json"}' \
  http://<host>/api/reports/generate/
curl http://<host>/health/
```

A successful deployment returns HTTP 200/201 for each call, shows non-zero asset counts in `/health/`, and produces a report download. Refer to [README.md](../README.md#troubleshooting) for common failures and to [API.md](API.md) for full request/response shapes.
