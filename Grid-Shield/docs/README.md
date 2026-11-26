# Grid-Shield documentation index

This index is the recommended reading order for the Grid-Shield repository. The root [README.md](../README.md) is the complete project guide; these documents provide deeper reference material.

## 1. Start here

1. [Root README](../README.md) — product overview, safety statement, architecture diagrams, data model, repository structure, ordered commands, API overview and GitHub deployment.
2. [Architecture](ARCHITECTURE.md) — data-flow diagrams, ingestion sequence, detection sequence and incident lifecycle.
3. [Database](DATABASE.md) — entity relationships, table responsibilities, constraints and indexes.
4. [API reference](API.md) — method-by-method endpoint documentation with request and response examples.
5. [Deployment](DEPLOYMENT.md) — local, Docker and production deployment checklists.

## 2. Ordered command path

Run these from the `Grid-Shield/Grid-Shield` Django project folder inside the repository.

```powershell
git clone https://github.com/Njbalamani/Grid-Shield.git
Set-Location .\Grid-Shield\Grid-Shield
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py createsuperuser
python datasets/generate_synthetic_data.py
python manage.py seed_demo
python manage.py collectstatic --noinput
python manage.py test
python manage.py runserver
```

## 3. Documentation map

| Document | Use it when |
| --- | --- |
| [README](../README.md) | You need the whole project story, diagrams, structure and command order |
| [Architecture](ARCHITECTURE.md) | You need to understand how telemetry becomes a finding, detection or incident |
| [Database](DATABASE.md) | You need model fields, ownership, relationships or index details |
| [API](API.md) | You need an endpoint, role requirement, filter or example payload |
| [Deployment](DEPLOYMENT.md) | You need Docker, TLS, Celery, PostgreSQL or production hardening steps |

## 4. Important safety rule

Grid-Shield is monitoring-only. It never publishes control commands and never writes to field devices. Live MQTT is opt-in and read-only. All bundled data is synthetic.

## 5. Author and license

Created and maintained by **n j bala manikantan**. Released under the MIT License; see [LICENSE](../LICENSE).
