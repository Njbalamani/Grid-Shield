# Grid-Shield

**AI-powered industrial control system, SCADA and smart grid security monitoring platform**

**Repository:** <https://github.com/Njbalamani/Grid-Shield><br>
**Author:** n j bala manikantan

GridShield is a Django-based operations console for industrial cybersecurity. It models an OT environment (PLCs, RTUs, HMIs, gateways, sensors and SCADA servers), ingests telemetry and event data from synthetic generators, SCADA log imports, MQTT topics and network flow records, applies rule-based and machine-learning detection, and presents findings, threat detections, incidents and reports in a live dashboard.

| Property | Value |
| --- | --- |
| Project folder | `Grid-Shield/Grid-Shield` (repository / full Django project) |
| GitHub repository | `Njbalamani/Grid-Shield` |
| Author | n j bala manikantan |
| Language / runtime | Python 3.12 |
| Web framework | Django 6.1 + Django REST Framework |
| Databases | PostgreSQL (production) / SQLite (local development default) |
| Async | Celery + Redis |
| Messaging | MQTT via Mosquitto (read-only, opt-in) |
| Machine learning | scikit-learn Isolation Forest and Random Forest, pandas, numpy |
| Front end | Django templates, Three.js, GSAP, Chart.js (no Bootstrap) |
| Default mode | `simulation` |
| License | MIT, Copyright (c) 2026 n j bala manikantan |

---

## Table of contents

1. [Overview](#overview)
2. [Safety statement](#safety-statement)
3. [Feature map](#feature-map)
4. [Architecture](#architecture)
5. [Data model](#data-model)
6. [Repository structure](#repository-structure)
7. [Command reference in order](#command-reference-in-order)
8. [Installation](#installation)
9. [Environment variables](#environment-variables)
10. [First-use workflow](#first-use-workflow)
11. [API overview](#api-overview)
12. [Dashboard guide](#dashboard-guide)
13. [AI and ML explanation](#ai-and-ml-explanation)
14. [Testing guide](#testing-guide)
15. [GitHub deployment](#github-deployment)
16. [Docker deployment](#docker-deployment)
17. [Production hardening](#production-hardening)
18. [Troubleshooting](#troubleshooting)
19. [Roadmap](#roadmap)
20. [Author](#author)
21. [License](#license)

---

## Overview

GridShield is deliberately built as a **monitoring and analysis platform**, not a control platform. It answers four operational questions:

1. **What assets exist and how are they connected?** — asset inventory, grouping, zones, protocols, 3D relationship graph.
2. **What is happening right now?** — sensor readings, SCADA events, MQTT traffic and network flows, all time-stamped and attributed to assets.
3. **What looks abnormal?** — Isolation Forest sensor anomalies, allow-list and frequency rules for MQTT, SCADA severity/time rules, network relationship and volume rules.
4. **What should an analyst do?** — risk-scored threat detections, incident assignment and notes, exportable JSON/CSV reports.

The system ships with a deterministic synthetic industrial environment (`northwind-ops`) so a fresh installation can be populated in one command without connecting to real equipment. Live monitoring is disabled unless explicitly enabled, and even then the listener only subscribes.

Detailed references:

- [Documentation index and reading order](Grid-Shield/docs/README.md)
- [REST API reference](Grid-Shield/docs/API.md)
- [Architecture and data flow](Grid-Shield/docs/ARCHITECTURE.md)
- [Database schema and indexes](Grid-Shield/docs/DATABASE.md)
- [Deployment guide](Grid-Shield/docs/DEPLOYMENT.md)

---

## Safety statement

> **Read this before enabling live data.**

- GridShield **never sends control commands**. There is no publish path, no write-to-broker code path and no actuator command endpoint. The MQTT listener subscribes only.
- **Simulation mode is the default.** `GRIDSHIELD_MODE=simulation` and `GRIDSHIELD_ENABLE_MQTT=false` are the shipped defaults. All generated data is artificial.
- Live MQTT is **opt-in** with `GRIDSHIELD_ENABLE_MQTT=true`. Without it, `python manage.py mqtt_listen ...` refuses to start.
- Live topics are **allow-listed** via `GRIDSHIELD_MQTT_TOPICS` plus enabled `MQTTSubscription` rows. Messages on other topics are recorded and flagged as findings, never acted upon.
- Payloads are validated: they must be JSON objects containing a recognized monitoring field, and `value` must be finite and numeric. Invalid payloads become findings.
- Findings and detections are **advisory**. They are decision support for qualified operators; they must never trigger automated operational action.
- The bundled Mosquitto configuration allows anonymous access **for the local simulated broker only**. Do not expose it to an untrusted network; require TLS and credentials for any real deployment.
- Deploy behind authentication and TLS. Do not use the development secret key, and do not run with `DEBUG=true` outside a trusted workstation.

---

## Feature map

| Domain | Capabilities | Primary app |
| --- | --- | --- |
| Identity and tenancy | Organizations, users with `admin` / `analyst` / `viewer` roles, token and session authentication, scoped querysets | `accounts`, `core` |
| Asset inventory | Device groups, industrial assets, relationships, zones, protocols, health status, simulated/live provenance, 3D positions | `assets` |
| SCADA | Log/text/JSON import, normalized events, import audit records, severity/frequency/off-hours rules | `scada` |
| MQTT | Allow-listed read-only listener, message capture, topic activity baselines, subscriptions, simulation traffic | `mqtt` |
| Sensors | Seven metric baselines, deterministic simulation, Isolation Forest anomaly detection | `sensors` |
| Network | Flow events, cross-zone and high-frequency rules, simulation with injected anomalies | `network` |
| AI/ML | Anomaly findings, Random Forest threat scoring, model performance history, persisted model artifact | `ai` |
| Incidents | Create from finding, assign, note, resolve, severity/status workflow, recommendations | `incidents` |
| Reports | Overview, inventory, SCADA, MQTT, sensor, network, incident and AI threat reports in JSON or CSV | `reports` |
| Dashboard | Public landing page, public health endpoint, login, command center, asset/finding/incident views | `dashboard`, `core` |
| Audit | Signal-driven `AuditLog` for creates/updates/deletes with sensitive-field redaction | `core` |
| Automation | Celery tasks for simulation and analysis, Redis broker and result backend | `mqtt`, `sensors`, `network` |

---

## Architecture

```mermaid
flowchart TB
    subgraph Sources["Data sources"]
        CSV["Synthetic CSV datasets<br/>datasets/*.csv"]
        SCADA["SCADA log / JSON import<br/>POST /api/scada/ingest/"]
        MQTT["Mosquitto broker<br/>read-only subscriber"]
        NET["Network flow records<br/>POST /api/network/ingest/"]
        SENS["Sensor readings<br/>POST /api/sensors/simulate/"]
    end

    subgraph App["GridShield Django application"]
        API["Django REST Framework<br/>token + session auth"]
        SVC["Domain services<br/>normalize, validate, persist"]
        RULES["Rule engines<br/>SCADA / MQTT / network"]
        ML["ML layer<br/>IsolationForest + RandomForest"]
        ORCH["AI orchestration<br/>findings to detections to incidents"]
        DASH["Dashboard views + context<br/>Three.js / GSAP / Chart.js"]
    end

    subgraph Storage["State and infrastructure"]
        DB[("PostgreSQL / SQLite")]
        MODELS[("datasets/models/<br/>event_classifier.joblib")]
        REDIS[("Redis<br/>Celery broker + results")]
        STATIC["WhiteNoise staticfiles"]
    end

    OUT["Reports JSON/CSV<br/>AuditLog<br/>/health/"]

    CSV --> SVC
    SCADA --> API --> SVC
    MQTT -->|"allow-listed subscribe only"| SVC
    NET --> API --> SVC
    SENS --> SVC

    SVC --> DB
    SVC --> RULES --> ML
    RULES --> ORCH
    ML --> MODELS
    ML --> ORCH
    ORCH --> DB
    DB --> DASH
    DB --> OUT
    DASH --> STATIC
    API <--> REDIS
```

The layered request flow is:

```mermaid
flowchart LR
    U["Operator / analyst / API client"] --> W["Gunicorn + WhiteNoise"]
    W --> M["AuditContextMiddleware + Django auth"]
    M --> V["View or ViewSet"]
    V --> P["Permission check<br/>admin / analyst / viewer"]
    P --> S["Service function"]
    S --> O[(ORM)]
    S --> T["Celery task (optional)"]
    T --> R[(Redis)]
    O --> D[(Database)]
    S --> F["Finding / Detection / Incident"]
    F --> D
    D --> J["Template context or JSON response"]
```

The detection and response lifecycle is deliberately one-way: telemetry becomes a finding, a finding becomes a risk-scored detection, and a high-risk detection may become an incident. No step writes back to field devices.

```mermaid
sequenceDiagram
    participant SRC as Telemetry source
    participant API as REST API / seed_demo
    participant SVC as Validation service
    participant RULES as Rule + ML engine
    participant F as AnomalyFinding
    participant D as ThreatDetection
    participant I as SecurityIncident
    participant U as Analyst

    SRC->>API: SCADA / MQTT / network / sensor record
    API->>SVC: normalize + validate + scope to organization
    SVC->>RULES: analyze asset/zone/time context
    RULES->>F: create advisory finding with evidence
    RULES->>D: score risk with Random Forest + severity
    D->>I: create incident when risk >= 70
    U->>I: assign, note, resolve
    I-->>U: timeline + audit evidence
```

### Deployment topology

```mermaid
flowchart LR
    CLIENT["Browser / analyst / API client"] --> TLS["TLS reverse proxy"]
    TLS --> GUNICORN["Gunicorn + WhiteNoise<br/>Grid-Shield container"]
    GUNICORN --> POSTGRES[("PostgreSQL<br/>security records")]
    GUNICORN --> REDIS[("Redis<br/>Celery broker/results")]
    CELERY["Celery worker"] --> REDIS
    CELERY --> POSTGRES
    BROKER["Mosquitto<br/>read-only local broker"] -.->|"opt-in subscribe"| GUNICORN
    GUNICORN --> STATIC["staticfiles / CDN"]
    POSTGRES --> BACKUPS[("Encrypted backups")]
```

Further detail, including sequence diagrams for ingestion, detection and incident lifecycle, is in [Grid-Shield/docs/ARCHITECTURE.md](Grid-Shield/docs/ARCHITECTURE.md).

### Data flow summary

1. **Simulation**: `seed_demo` loads CSV datasets into assets, readings, events, messages and flows; API simulation endpoints can add more.
2. **Ingestion**: SCADA text/JSON, MQTT messages and network records are normalized, validated and stored against an organization and, where identifiable, an asset.
3. **Detection**: rule engines and Isolation Forest create `AnomalyFinding` rows. The AI orchestration layer converts open findings into `ThreatDetection` rows with a model-derived risk score.
4. **Response**: high-risk detections create `SecurityIncident` rows; analysts assign, annotate and resolve them.
5. **Reporting and visibility**: `Report` rows hold generated JSON/CSV; the dashboard aggregates the same tables into charts, a topology graph and alert lists.

---

## Data model

Twenty domain models are organized around `Organization`. Full field and index detail is in [Grid-Shield/docs/DATABASE.md](Grid-Shield/docs/DATABASE.md).

```mermaid
erDiagram
    Organization ||--o{ User : has
    Organization ||--o{ AuditLog : records
    User ||--o{ AuditLog : generates
    Organization ||--o{ DeviceGroup : contains
    DeviceGroup ||--o{ DeviceGroup : parents
    Organization ||--o{ IndustrialAsset : owns
    DeviceGroup ||--o{ IndustrialAsset : groups
    IndustrialAsset ||--o{ AssetRelationship : is_source
    IndustrialAsset ||--o{ AssetRelationship : is_target
    Organization ||--o{ SensorReading : holds
    IndustrialAsset ||--o{ SensorReading : measures
    Organization ||--o{ SCADAEvent : collects
    IndustrialAsset ||--o{ SCADAEvent : emits
    Organization ||--o{ SCADAImport : tracks
    User ||--o{ SCADAImport : uploads
    Organization ||--o{ MQTTMessage : receives
    IndustrialAsset ||--o{ MQTTMessage : publishes
    Organization ||--o{ MQTTTopicActivity : tracks
    Organization ||--o{ MQTTSubscription : configures
    Organization ||--o{ NetworkEvent : observes
    IndustrialAsset ||--o{ NetworkEvent : sends
    IndustrialAsset ||--o{ NetworkEvent : receives_events
    Organization ||--o{ AnomalyFinding : flags
    IndustrialAsset ||--o{ AnomalyFinding : concerns
    Organization ||--o{ ThreatDetection : correlates
    AnomalyFinding ||--o{ ThreatDetection : escalates
    IndustrialAsset ||--o{ ThreatDetection : implicates
    Organization ||--o{ SecurityIncident : manages
    IndustrialAsset ||--o{ SecurityIncident : affects
    AnomalyFinding ||--o{ SecurityIncident : triggers
    ThreatDetection ||--o{ SecurityIncident : corroborates
    User ||--o{ SecurityIncident : creates
    SecurityIncident ||--o{ IncidentAssignment : has
    User ||--o{ IncidentAssignment : receives
    User ||--o{ IncidentAssignment : delegates
    SecurityIncident ||--o{ IncidentNote : documents
    User ||--o{ IncidentNote : authors
    Organization ||--o{ Report : archives
    User ||--o{ Report : requests

    Organization {
        bigint id PK
        varchar name
        varchar slug
        varchar industry
        text description
        timestamp created_at
        timestamp updated_at
    }
    User {
        bigint id PK
        varchar username
        varchar role
        bigint organization_id FK
        varchar phone
        boolean is_active
        timestamp created_at
    }
    AuditLog {
        bigint id PK
        bigint user_id FK
        varchar action
        varchar content_type_label
        varchar object_id
        jsonb details
        inet ip_address
        timestamp created_at
    }
    DeviceGroup {
        bigint id PK
        bigint organization_id FK
        varchar name
        varchar slug
        varchar category
        varchar zone
        bigint parent_id FK
    }
    IndustrialAsset {
        bigint id PK
        bigint organization_id FK
        bigint device_group_id FK
        varchar asset_id
        varchar name
        varchar asset_type
        varchar protocol
        varchar health_status
        boolean is_active
        boolean is_simulated
        varchar data_source
        float position_x
        float position_y
        float position_z
        jsonb metadata
    }
    AssetRelationship {
        bigint id PK
        bigint source_id FK
        bigint target_id FK
        varchar relationship_type
        jsonb evidence
    }
    SensorReading {
        bigint id PK
        bigint organization_id FK
        bigint asset_id FK
        varchar metric
        float value
        varchar unit
        timestamp timestamp
        varchar data_source
    }
    SCADAEvent {
        bigint id PK
        bigint organization_id FK
        bigint asset_id FK
        varchar event_id
        timestamp timestamp
        varchar event_type
        varchar severity
        float value
        text message
        varchar source
    }
    SCADAImport {
        bigint id PK
        bigint organization_id FK
        bigint imported_by_id FK
        varchar file_name
        int records_count
        int anomalies_count
        varchar status
    }
    MQTTMessage {
        bigint id PK
        bigint organization_id FK
        bigint asset_id FK
        varchar topic
        jsonb payload
        text payload_text
        timestamp received_at
        boolean is_authorized
        varchar data_source
    }
    MQTTTopicActivity {
        bigint id PK
        bigint organization_id FK
        varchar topic
        int message_count
        float baseline_rate
        float current_rate
        float anomaly_score
    }
    MQTTSubscription {
        bigint id PK
        bigint organization_id FK
        varchar topic
        boolean enabled
    }
    NetworkEvent {
        bigint id PK
        bigint organization_id FK
        bigint source_asset_id FK
        bigint destination_asset_id FK
        varchar protocol
        int source_port
        int destination_port
        bigint bytes_sent
        bigint bytes_received
        timestamp timestamp
    }
    AnomalyFinding {
        bigint id PK
        bigint organization_id FK
        bigint asset_id FK
        varchar kind
        varchar severity
        varchar title
        varchar detector
        float score
        jsonb evidence
        varchar status
        timestamp detected_at
    }
    ThreatDetection {
        bigint id PK
        bigint organization_id FK
        bigint finding_id FK
        bigint asset_id FK
        varchar category
        int risk_score
        float confidence
        varchar model_name
        jsonb features
        varchar status
    }
    ModelPerformance {
        bigint id PK
        varchar model_name
        varchar model_type
        int dataset_size
        float accuracy
        float precision
        float recall
        float f1_score
        timestamp trained_at
    }
    SecurityIncident {
        bigint id PK
        bigint organization_id FK
        bigint asset_id FK
        bigint finding_id FK
        bigint detection_id FK
        bigint created_by_id FK
        varchar title
        varchar severity
        varchar status
        varchar category
        timestamp resolved_at
    }
    IncidentAssignment {
        bigint id PK
        bigint incident_id FK
        bigint assigned_to_id FK
        bigint assigned_by_id FK
        boolean active
        timestamp assigned_at
    }
    IncidentNote {
        bigint id PK
        bigint incident_id FK
        bigint author_id FK
        text note
        timestamp created_at
    }
    Report {
        bigint id PK
        bigint organization_id FK
        bigint created_by_id FK
        varchar title
        varchar kind
        varchar format
        varchar status
        text content
        timestamp generated_at
    }
```

---

## Repository structure

```text
Grid-Shield/                                  GitHub repository root
├── README.md                                 Professional project guide (this file)
├── LICENSE                                   MIT license, author n j bala manikantan
├── .github/
│   └── workflows/
│       └── ci.yml                            Builds the nested Django project
└── Grid-Shield/                              Full Django project
    ├── manage.py                             Django management entry point
    ├── requirements.txt                      Pinned / floored Python dependencies
    ├── .env.example                          Environment template (copy to .env)
    ├── .gitignore                            Excludes secrets, databases, caches, model artifacts
    ├── LICENSE                               Project-local MIT license
    ├── README.md                             Project-local copy of this guide
    ├── Dockerfile                            Python 3.12 / Gunicorn image
    ├── docker-compose.yml                    web, celery, redis, postgres, mosquitto
    ├── .github/
    │   └── workflows/
    │       └── ci.yml                        Project-local CI copy
    ├── docker/
    │   └── mosquitto/
    │       └── mosquitto.conf                Local read-only broker listener configuration
    ├── docs/
    │   ├── README.md                         Documentation index and reading order
    │   ├── API.md                            Endpoint reference with request/response examples
    │   ├── ARCHITECTURE.md                   Diagrams and end-to-end data flow
    │   ├── DATABASE.md                       ER diagram, tables, constraints, indexes
    │   └── DEPLOYMENT.md                     Local, Docker and production deployment
    ├── gridshield/                           Project settings, URLs, WSGI/ASGI, Celery app
    ├── apps/
    │   ├── accounts/                         Custom user, organizations, token endpoint
    │   ├── core/                             Organization, AuditLog, permissions, throttling, seed/prune commands
    │   ├── assets/                           Device groups, assets, relationships, risk scoring
    │   ├── scada/                            Events, imports, log parser, rules
    │   ├── mqtt/                             Messages, topics, subscriptions, listener
    │   ├── sensors/                          Readings, simulation, Isolation Forest
    │   ├── network/                          Flow events, simulation, rules
    │   ├── ai/                               Findings, detections, ML, correlation, explainability
    │   ├── incidents/                        Incident workflow, assignments, notes, timeline
    │   ├── reports/                          Report generation and download
    │   └── dashboard/                        Template views, context aggregation, health
    ├── datasets/                             Synthetic CSVs, generator, generated models/
    ├── templates/                            Base, home, login, dashboard pages
    ├── static/                               css/app.css and js/app.js
    └── db.sqlite3                            Local development database (ignored)
```

The following paths are generated and should not be edited by hand: `datasets/models/` (trained model artifacts) and `staticfiles/` (collected static files).

---

## Command reference in order

Use this as the single ordered checklist for a fresh machine. Every command is safe to copy from top to bottom.

### 1. Clone and enter the project

```powershell
git clone https://github.com/Njbalamani/Grid-Shield.git
Set-Location .\Grid-Shield\Grid-Shield
```

### 2. Create the Python environment

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 3. Configure the environment

```powershell
Copy-Item .env.example .env
notepad .env
```

### 4. Prepare the database

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py createsuperuser
```

### 5. Build a realistic demo dataset

```powershell
python datasets/generate_synthetic_data.py
python manage.py seed_demo
python manage.py collectstatic --noinput
```

### 6. Verify quality and run

```powershell
python manage.py test
python manage.py runserver
```

### 7. Operate and maintain

```powershell
python manage.py prune_data --days 90 --dry-run
python manage.py prune_data --days 90 --confirm
python manage.py prune_data --days 90 --confirm --include-findings --include-incidents --include-audit-logs
```

### 8. Publish changes

```powershell
git status --short --branch
git add -A
git commit -m "Describe the change"
git pull --rebase origin main
git push origin main
```

---

## Installation

Use Python 3.12. The commands below are ordered: run them top to bottom.

### Windows PowerShell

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

If PowerShell blocks the virtual environment activation script, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` once in that terminal and retry.

### macOS / Linux

```bash
git clone https://github.com/Njbalamani/Grid-Shield.git
cd Grid-Shield/Grid-Shield
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
${EDITOR:-nano} .env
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

For local development, `GRIDSHIELD_DEBUG=true` is convenient. Set a fresh `GRIDSHIELD_SECRET_KEY` even on a workstation if the service will be reachable from other machines. The default database is SQLite; no Redis, PostgreSQL or Mosquitto service is required for simulation-only use because endpoints call services directly and Celery tasks are optional.

Verify the installation:

- Dashboard: <http://127.0.0.1:8000/>
- Health: <http://127.0.0.1:8000/health/>
- API collections: `/api/assets/assets/` (under the `/api/assets/` prefix), `/api/ai/findings/`, `/api/incidents/incidents/`
- OpenAPI schema: <http://127.0.0.1:8000/api/schema/>
- Django admin: `/admin/` using the superuser created above

Retention preview and pruning:

```powershell
python manage.py prune_data --days 90 --dry-run
python manage.py prune_data --days 90 --confirm
python manage.py prune_data --days 90 --confirm --include-findings --include-incidents --include-audit-logs
```

---

## Environment variables

All variables are read in `gridshield/settings.py`. Copy `.env.example` to `.env`; the file is loaded automatically at startup. `GRIDSHIELD_MODEL_DIR` is **automatic**: settings create `datasets/models/` on boot and there is no reason to set it.

| Variable | Default | Purpose |
| --- | --- | --- |
| `GRIDSHIELD_SECRET_KEY` | Insecure development key | Django signing key; must be replaced in any shared environment |
| `GRIDSHIELD_DEBUG` | `true` | Django debug mode; set `false` outside local development |
| `GRIDSHIELD_ALLOWED_HOSTS` | `localhost,127.0.0.1,testserver` | Comma-separated allowed Host headers |
| `GRIDSHIELD_MODE` | `simulation` | Reported operating mode; simulation is the default |
| `GRIDSHIELD_ENABLE_MQTT` | `false` | Enables the read-only MQTT listener command |
| `GRIDSHIELD_MQTT_BROKER_HOST` | `localhost` | Broker host used by the listener |
| `GRIDSHIELD_MQTT_BROKER_PORT` | `1883` | Broker port |
| `GRIDSHIELD_MQTT_USERNAME` | empty | Optional broker username |
| `GRIDSHIELD_MQTT_PASSWORD` | empty | Optional broker password |
| `GRIDSHIELD_MQTT_TOPICS` | `gridshield/+/telemetry,gridshield/+/status,gridshield/+/events` | Comma-separated allow-list of subscribed topic filters (`+`, `#` supported) |
| `GRIDSHIELD_MQTT_TLS` | `false` | Enable TLS for the listener |
| `GRIDSHIELD_MQTT_CLIENT_ID` | `gridshield-monitor` | MQTT client identifier |
| `GRIDSHIELD_CELERY_BROKER_URL` | `redis://localhost:6379/0` | Celery broker URL |
| `GRIDSHIELD_CELERY_RESULT_BACKEND` | `redis://localhost:6379/1` | Celery result backend URL |
| `GRIDSHIELD_CELERY_TASK_ALWAYS_EAGER` | `false` | Run tasks inline instead of through workers |
| `GRIDSHIELD_DB_ENGINE` | `django.db.backends.sqlite3` | Set to `django.db.backends.postgresql` for PostgreSQL |
| `GRIDSHIELD_DB_NAME` | `db.sqlite3` | SQLite file name or PostgreSQL database name |
| `GRIDSHIELD_DB_USER` | `gridshield` | PostgreSQL user |
| `GRIDSHIELD_DB_PASSWORD` | empty | PostgreSQL password; required by Docker Compose |
| `GRIDSHIELD_DB_HOST` | `localhost` | PostgreSQL host |
| `GRIDSHIELD_DB_PORT` | `5432` | PostgreSQL port |
| `GRIDSHIELD_DB_CONN_MAX_AGE` | `60` | Persistent PostgreSQL connection lifetime in seconds |
| `GRIDSHIELD_DB_SSLMODE` | `prefer` | PostgreSQL SSL mode |
| `GRIDSHIELD_MAX_UPLOAD_MB` | `5` | Maximum SCADA log upload size |
| `GRIDSHIELD_SENSOR_WINDOW` | `8` | Rolling window used by sensor anomaly features |
| `GRIDSHIELD_TOKEN_THROTTLE_RATE` | `20/min` | Token endpoint rate limit |
| `GRIDSHIELD_ANALYSIS_THROTTLE_RATE` | `10/min` | Full analysis endpoint rate limit |
| `GRIDSHIELD_LOG_LEVEL` | `INFO` | Root console log level |

When `GRIDSHIELD_DEBUG=false`, Django automatically enables HTTPS redirects, secure session/CSRF cookies, HSTS and `X_FRAME_OPTIONS=DENY`. Terminate TLS at a reverse proxy and set `SECURE_PROXY_SSL_HEADER` behaviour by keeping the proxy's `X-Forwarded-Proto` header correct.

---

## First-use workflow

1. **Confirm the environment.** `python manage.py check` should report zero issues. `GET /health/` should return `"status": "ok"`.
2. **Create an account.** `python manage.py createsuperuser`, then assign roles (`admin`, `analyst`, `viewer`) as needed in `/admin/`.
3. **Populate the demo organization.** `python manage.py seed_demo` creates the `northwind-ops` organization, twelve assets, sensor readings, SCADA events, MQTT messages, network events, a trained model, findings, detections, incidents and an overview report. Use `--force` to rebuild an existing demo dataset.
4. **Regenerate source data if desired.** `python datasets/generate_synthetic_data.py` rewrites the CSVs deterministically; re-run `seed_demo --force` afterwards to load them.
5. **Sign in.** Open `/login/` with your superuser credentials to access `/dashboard/`.
6. **Obtain an API token.** `POST /api/accounts/token/` with `{"username": "...", "password": "..."}` and use `Authorization: Token <key>` for subsequent calls.
7. **Generate more telemetry (optional).**
   - `POST /api/sensors/simulate/` with `{"hours": 24, "interval_minutes": 15}`
   - `POST /api/mqtt/simulate/` with `{"count": 20, "include_anomaly": true}`
   - `POST /api/network/simulate/` with `{"count": 50, "include_anomaly": true}`
8. **Run analysis.** `POST /api/sensors/analyze/`, `POST /api/network/analyze/` and `POST /api/ai/analyze/`. The AI endpoint runs all four analyzers and creates threat detections.
9. **Work incidents.** Use `POST /api/incidents/incidents/{id}/assign/`, `/note/` and `/resolve/`, or the dashboard incident page.
10. **Export a report.** `POST /api/reports/generate/` with `{"kind": "overview", "format": "json"}`, then `GET /api/reports/reports/{id}/download/`.
11. **Optional live MQTT.** Only in a controlled environment: set `GRIDSHIELD_ENABLE_MQTT=true`, configure broker settings and topics, then run `python manage.py mqtt_listen --organization 1`. This process only subscribes.

---

## API overview

Authentication uses Django REST Framework token authentication or session authentication. All endpoints except `GET /api/`, `GET /api/schema/`, `POST /api/accounts/token/`, `/`, `/login/`, `/logout/` and `/health/` require authentication.

| Role | Read (`GET`) | Write (`POST`/`PATCH`/`DELETE`) |
| --- | --- | --- |
| `viewer` | All authenticated read endpoints | None |
| `analyst` | All authenticated read endpoints | Ingest, simulate, analyze, findings/incidents workflow, reports, domain records |
| `admin` | All authenticated read endpoints | Everything, including users and organizations |

Common conventions:

- List responses are paginated with `count`, `next`, `previous`, `results` (50 per page).
- Most list endpoints support `?search=...` and `?ordering=...`.
- Ingestion, analysis and search endpoints resolve the organization from `?organization=` or request body `organization` for admins; analysts and viewers are always scoped to their own organization.
- Errors use standard DRF shapes such as `{"detail": "..."}` with HTTP 400, 401, 403, 404, 413 or 429.
- `POST /api/accounts/token/` and `POST /api/ai/analyze/` are rate limited by `GRIDSHIELD_TOKEN_THROTTLE_RATE` and `GRIDSHIELD_ANALYSIS_THROTTLE_RATE`.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/` | Public API index listing endpoint groups |
| `GET` | `/api/schema/` | Public OpenAPI schema |
| `POST` | `/api/accounts/token/` | Obtain an API token (public) |
| `GET` | `/api/accounts/me/` | Current user, role, organization, mode, MQTT flag |
| `GET`, `POST` | `/api/accounts/users/`, `/api/accounts/organizations/` | User and organization collections |
| `GET` | `/api/core/audit-logs/` | Admin-only audit trail with action, type, user and date filters |
| `GET` | `/api/search/` | Cross-domain search across assets, findings, incidents, reports, SCADA events and MQTT messages |
| `GET`, `POST` | `/api/assets/assets/` | Assets (router under the `/api/assets/` prefix) |
| `GET` | `/api/assets/assets/summary/` | Asset totals and health distribution |
| `GET` | `/api/assets/assets/graph/` | Node/edge topology for the 3D view |
| `GET` | `/api/assets/assets/risk/` | Per-asset risk scores derived from active findings, detections and incidents |
| `GET`, `POST` | `/api/assets/device-groups/`, `/api/assets/relationships/` | Groups and relationships |
| `POST` | `/api/scada/ingest/` | Import SCADA text or uploaded log file |
| `GET` | `/api/scada/events/`, `/api/scada/imports/` | Events and import audit records |
| `POST` | `/api/mqtt/ingest/` | Record a single MQTT message |
| `POST` | `/api/mqtt/simulate/` | Generate simulated MQTT traffic |
| `GET` | `/api/mqtt/messages/`, `/api/mqtt/topics/`, `/api/mqtt/subscriptions/` | MQTT records, baselines and subscriptions |
| `POST` | `/api/sensors/simulate/` | Generate sensor readings |
| `POST` | `/api/sensors/analyze/` | Run Isolation Forest analysis |
| `GET` | `/api/sensors/readings/`, `/api/sensors/readings/metrics/` | Readings and known metrics |
| `POST` | `/api/network/ingest/` | Ingest one or many flow records |
| `POST` | `/api/network/simulate/` | Generate simulated flows |
| `POST` | `/api/network/analyze/` | Run network rules |
| `GET` | `/api/network/events/` | Flow records |
| `POST` | `/api/ai/analyze/` | Run all analyzers plus threat detection |
| `GET` | `/api/ai/findings/`, `/api/ai/detections/`, `/api/ai/models/` | Findings, detections, model performance |
| `GET` | `/api/ai/explain/` | Ranked feature importances and latest model metrics |
| `GET` | `/api/ai/correlate/` | Multi-signal correlation groups within a configurable time window |
| `POST` | `/api/ai/findings/{id}/acknowledge/`, `/api/ai/findings/{id}/resolve/` | Finding workflow |
| `POST` | `/api/incidents/create/` | Create an incident manually |
| `GET`, `POST` | `/api/incidents/incidents/` | Incident collection |
| `POST` | `/api/incidents/incidents/{id}/assign/`, `/note/`, `/resolve/` | Incident workflow |
| `GET` | `/api/incidents/incidents/{id}/timeline/` | Combined incident, evidence, assignment, note and audit timeline |
| `GET` | `/api/incidents/assignments/`, `/api/incidents/notes/` | Assignment and note history |
| `POST` | `/api/reports/generate/` | Generate a JSON or CSV report |
| `GET` | `/api/reports/reports/`, `/api/reports/reports/{id}/download/` | Report list and file download |
| `GET` | `/health/` | Public JSON health snapshot |
| `GET` | `/`, `/login/`, `/logout/` | Public landing page and session auth |
| `GET` | `/dashboard/`, `/dashboard/assets/`, `/dashboard/findings/`, `/dashboard/incidents/` | Login-protected pages |

A compact token-authenticated example:

```powershell
$token = (Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/accounts/token/" -ContentType "application/json" -Body '{"username":"admin","password":"your-password"}').token
$headers = @{ Authorization = "Token $token" }
Invoke-RestMethod -Headers $headers -Uri "http://127.0.0.1:8000/api/assets/assets/summary/"
Invoke-RestMethod -Method Post -Headers $headers -ContentType "application/json" -Uri "http://127.0.0.1:8000/api/ai/analyze/" -Body '{"organization":1}'
```

Full method-by-method documentation with request and response bodies is in [Grid-Shield/docs/API.md](Grid-Shield/docs/API.md).

---

## Dashboard guide

| Page | Path | What it shows |
| --- | --- | --- |
| Landing | `/` | Product overview and sign-in entry point |
| Command center | `/dashboard/` | KPI cards, sensor trend, SCADA timeline, MQTT activity, findings by kind, model performance, incident list, 3D topology |
| Assets | `/dashboard/assets/` | Inventory table with type, zone, protocol, health and provenance |
| Findings | `/dashboard/findings/` | Anomaly findings with severity, detector, score and status |
| Incidents | `/dashboard/incidents/` | Incidents with severity, status, asset linkage and timestamps |
| Health | `/health/` | Public JSON snapshot: mode, MQTT flag, organization, asset/finding/incident counts |

The dashboard uses Django template context rendered into a `json_script` block, then hydrates Three.js for the asset topology, GSAP for interface transitions and Chart.js for time series and distributions. There is no Bootstrap dependency; styling lives in `static/css/app.css` and behavior in `static/js/app.js`. All dashboard pages except the landing and health endpoints require a logged-in session.

The topology view uses `IndustrialAsset.position_x/y/z` and `AssetRelationship` edges. Health chips reflect `GRIDSHIELD_MODE` and `GRIDSHIELD_ENABLE_MQTT`, so an operator can see at a glance whether the console is in simulation mode and whether live monitoring is enabled.

---

## AI and ML explanation

GridShield combines deterministic rules with two scikit-learn models. All results are stored as findings and detections; none of them can issue control commands.

### Sensor anomalies — Isolation Forest

- Input: grouped `SensorReading` series per asset and metric, ordered by timestamp.
- Features: raw `value`, rolling mean, rolling standard deviation, absolute delta and hour of day. The rolling window is `GRIDSHIELD_SENSOR_WINDOW` (default 8), clamped to the series length.
- Model: `IsolationForest(n_estimators=120, contamination=0.08, random_state=42)`.
- Interpretation: flagged rows are enriched with a rolling z-score, delta threshold and off-hours reason, then assigned `medium`, `high` or `critical` severity. Duplicate findings for the same asset/metric/timestamp/detector are suppressed.
- Recommendation text tells the analyst to correlate with SCADA events and nearby communications before any operational decision.

### Threat scoring — Random Forest

- Training frame: up to 600 rows each from SCADA events, MQTT messages, network events and sensor readings. Labels come from critical/warning severity, unauthorized topics and high byte volume. If there are fewer than two classes, a deterministic synthetic fallback frame is generated.
- Features: `hour`, `minute`, `severity_code`, `value`, `topic_length`, `payload_size`, `byte_volume`.
- Model: `RandomForestClassifier(n_estimators=80, max_depth=10, class_weight="balanced", random_state=42)`.
- Persistence: trained model and feature list are written with `joblib` to `datasets/models/event_classifier.joblib`; subsequent runs load the existing artifact. Accuracy, precision, recall and F1 are recorded in `ModelPerformance`.
- Scoring: each open finding is converted to a detection. Final risk is `0.65 × severity weight + 0.35 × model probability`, capped at 100. Severity weights are low 20, medium 45, high 70, critical 90. Detections with risk score 70 or above create a `SecurityIncident` unless one already exists.

### Rule engines

| Source | Rules |
| --- | --- |
| SCADA | Critical severity, repeated event bursts within 30 minutes, off-hours setpoint changes |
| MQTT | Topic outside the allow-list, invalid payload schema, message frequency above 3/min and 3× baseline, elevated topic activity |
| Network | High-frequency device pairs, communication crossing zone or device-group boundaries without a recorded relationship |

The models are advisory and are trained on synthetic or observational data. They are not safety-rated, are not calibrated for any specific facility, and must be reviewed by qualified OT personnel.

---

## Testing guide

Automated checks:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

`python manage.py test` is the supported test entry point. The repository ships a Django `TestCase` suite under `Grid-Shield/apps/<app>/tests.py`, and the root GitHub Actions workflow in `.github/workflows/ci.yml` runs the same checks on pushes and pull requests to `main`.

Recommended manual smoke sequence on a fresh database:

```bash
python manage.py migrate
python manage.py seed_demo
python manage.py shell -c "from apps.assets.models import IndustrialAsset; from apps.ai.models import AnomalyFinding, ThreatDetection; from apps.incidents.models import SecurityIncident; print(IndustrialAsset.objects.count(), AnomalyFinding.objects.count(), ThreatDetection.objects.count(), SecurityIncident.objects.count())"
```

Then verify:

- `GET /health/` returns `status: ok` with non-zero asset counts.
- `/dashboard/` renders the topology and charts after login.
- `POST /api/ai/analyze/` returns `analysis` counts and does not duplicate existing detections.
- `POST /api/reports/generate/` followed by the download endpoint returns valid JSON or CSV.
- `python manage.py mqtt_listen --organization 1` fails with a clear error while `GRIDSHIELD_ENABLE_MQTT=false`.

---

## GitHub deployment

The published repository is `Njbalamani/Grid-Shield`. Its root contains a `Grid-Shield/` folder that holds the full Django project.

### First publication from an existing local project

```powershell
Set-Location "C:\Users\bmani\OneDrive\Desktop\MY PROJECTS\Grid-Shield"
git remote add origin https://github.com/Njbalamani/Grid-Shield.git
git branch -M main
git status --short --branch
git push -u origin main
```

### Fresh clone on another machine

```powershell
git clone https://github.com/Njbalamani/Grid-Shield.git
Set-Location .\Grid-Shield\Grid-Shield
python -m pip install -r requirements.txt
python manage.py check
python manage.py migrate
python manage.py test
```

### Routine updates

```powershell
git status --short --branch
git pull --rebase origin main
git add -A
git commit -m "Describe the change"
git push origin main
```

Verify publication by opening <https://github.com/Njbalamani/Grid-Shield> and confirming that root `README.md`, root `LICENSE`, root `.github/workflows/ci.yml`, and the complete `Grid-Shield/` project folder with `manage.py`, `apps/`, `docs/` and `requirements.txt` are present on `main`.

---

## Docker deployment

The Compose stack defines five services: `web`, `celery`, `redis`, `postgres` and `mosquitto`.
`web` and `celery` build from the included Dockerfile and read `.env` via `env_file`; Compose overrides database, broker and MQTT hosts with service names. Run these commands from the `Grid-Shield/Grid-Shield` project folder.

```bash
cp .env.example .env
# Set GRIDSHIELD_SECRET_KEY, GRIDSHIELD_DEBUG=false, GRIDSHIELD_DB_PASSWORD,
# and add localhost,127.0.0.1 to GRIDSHIELD_ALLOWED_HOSTS.
docker compose config
docker compose up -d --build
docker compose ps
docker compose logs -f web celery
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py seed_demo
docker compose exec web python manage.py collectstatic --noinput
docker compose exec web python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/health/').read().decode())"
```

Open <http://localhost:8000/>. Migrations run automatically when `web` starts. Named volumes persist PostgreSQL data, Redis append-only data, Mosquitto state and logs, collected static files, and trained models.

Notes:

- `GRIDSHIELD_DB_PASSWORD` must be set in `.env`; Compose refuses to start otherwise. No production secret is hardcoded in the image or Compose file.
- The Mosquitto config permits anonymous clients and is intended for the local simulated broker only. Keep port 1883 off public interfaces, or replace the config with authenticated TLS for real brokers.
- `GRIDSHIELD_ENABLE_MQTT` stays `false` by default. The listener runs as a separate command, not as a Compose service:
  `docker compose exec web python manage.py mqtt_listen --organization 1` after enabling it.
- To run analysis in the background via Celery, call the shared tasks such as `apps.sensors.tasks.analyze_sensor_data_task` with an organization ID from `docker compose exec web python manage.py shell`.

Detailed steps are in [Grid-Shield/docs/DEPLOYMENT.md](Grid-Shield/docs/DEPLOYMENT.md).

---

## Production hardening

- Replace `GRIDSHIELD_SECRET_KEY` with a unique random value stored in a secret manager or protected `.env`; never commit it.
- Set `GRIDSHIELD_DEBUG=false`, a strict `GRIDSHIELD_ALLOWED_HOSTS`, and terminate TLS at a trusted reverse proxy. Django then enables secure cookies, HSTS and frame denial.
- Use PostgreSQL with strong credentials, SSL (`GRIDSHIELD_DB_SSLMODE=require`), connection pooling where appropriate and encrypted backups.
- Run Gunicorn with multiple workers behind the proxy; keep WhiteNoise for static assets or serve them from a CDN.
- Keep Redis and Celery on a private network; restrict broker access and monitor queue depth and task failures.
- Tenant scoping is enforced in `request_organization`: admins may select an organization explicitly, while analysts and viewers are always restricted to their assigned organization. Users without an organization have no target context.
- Keep live MQTT disabled unless required. If enabled: TLS on, credentials on, a minimal topic allow-list, broker ACLs, restricted network reachability, and no publish permissions for the GridShield client.
- Treat findings, detections and audit logs as security records: restrict access, retain them per policy and monitor for tampering.
- Limit uploaded SCADA log size with `GRIDSHIELD_MAX_UPLOAD_MB`, tune built-in token/analysis throttles, and apply reverse-proxy rate limits to other write endpoints.
- Run as a non-root container user (the Dockerfile does), apply image patching, and pin or hash dependencies in high-assurance environments.
- Back up the database and `datasets/models/`; the classifier artifact can be retrained from data, but retaining it avoids cold-start variability.

---

## Troubleshooting

| Symptom | Likely cause | Resolution |
| --- | --- | --- |
| `System check identified no issues` but pages are empty | No demo data loaded | Run `python manage.py seed_demo` |
| `Simulation data already exists` | Demo assets present | Re-run with `python manage.py seed_demo --force` |
| `Read-only MQTT monitoring is disabled` | Live MQTT not enabled | Set `GRIDSHIELD_ENABLE_MQTT=true` only in a controlled environment |
| `paho-mqtt is required for live monitoring` | Client library missing | Install requirements (`pip install -r requirements.txt`) |
| `DisallowedHost` at `127.0.0.1` | Host not allowed | Add the host to `GRIDSHIELD_ALLOWED_HOSTS` |
| 404 or unstyled dashboard | Static files not collected | Run `python manage.py collectstatic --noinput` |
| `database is locked` on SQLite | Concurrent writers | Use PostgreSQL or Celery with a single writer; SQLite is for local dev only |
| PostgreSQL connection refused | Wrong host/credentials or service unhealthy | Check `docker compose ps`, `GRIDSHIELD_DB_HOST`, `GRIDSHIELD_DB_PASSWORD` |
| Health check fails inside Docker | Host header or startup timing | Include `127.0.0.1` in `GRIDSHIELD_ALLOWED_HOSTS`; wait for `start_period` |
| 401 on API calls | Missing or stale token | Re obtain a token via `POST /api/accounts/token/` and send `Authorization: Token <key>` |
| 403 on write endpoints | Viewer role | Use an `analyst` or `admin` account |
| MQTT findings for unauthorized topics | Topic outside allow-list | Intended behavior; review `GRIDSHIELD_MQTT_TOPICS` and broker ACLs |
| Stale threat scores | Cached classifier artifact | Remove `datasets/models/event_classifier.joblib` and re-run analysis to retrain |
| `python manage.py test` reports zero tests | Wrong working directory or discovery paths | Run it from the project root where `manage.py` lives |
| `/api/` returns 404 | URLs were not reloaded | Restart the development server after editing `gridshield/urls.py` |

---

## Roadmap

1. Expand the first-party Django test suite with property-based ingestion cases and additional permission matrices.
2. Hosted Swagger UI for the generated OpenAPI schema.
3. Configurable alert routing and notification channels for high-risk incidents.
4. Expanded SCADA protocol adapters with read-only connectors.
5. Configurable field-level redaction rules for audit details and exported reports.
6. Model drift monitoring and scheduled retraining through Celery beat.
7. Saved dashboard views and per-operator alert preferences.
8. Hardened broker profile with authenticated TLS as the shipping default for non-demo deployments.

---

## Author

**n j bala manikantan** — creator and maintainer of Grid-Shield.

- GitHub: <https://github.com/Njbalamani>
- Project repository: <https://github.com/Njbalamani/Grid-Shield>

---

## License

MIT License. Copyright (c) 2026 n j bala manikantan. See [LICENSE](LICENSE) for the full text.
