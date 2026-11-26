# GridShield architecture and data flow

GridShield is a modular Django monolith with a clear separation between transport (DRF and Django views), domain services, detection engines, persistence and presentation. The deployment topology can be a single SQLite-backed process for local simulation or a five-service Docker stack for integrated testing.

## System context

```mermaid
flowchart TB
    OP["Operator / SOC analyst"] -->|"HTTPS session"| UI["Django dashboard<br/>Three.js + GSAP + Chart.js"]
    API_CLIENT["Script / SIEM / API client"] -->|"Token auth"| DRF["Django REST Framework"]

    subgraph GS["GridShield application"]
        DRF --> PERM["Permissions and organization scoping"]
        UI --> PERM
        PERM --> SVC["Domain services"]
        SVC --> RULES["Detection engines"]
        RULES --> ORCH["AI orchestration"]
        SVC --> ORM["Django ORM"]
        ORCH --> ORM
        ORM --> AUDIT["Audit signals"]
    end

    SVC -->|"optional tasks"| CELERY["Celery workers"]
    CELERY --> REDIS[("Redis broker/results")]
    ORM --> DB[("PostgreSQL or SQLite")]
    AUDIT --> DB
    SVC --> ML[("datasets/models/<br/>joblib artifacts")]
    RULES --> ML
    ORM --> REPORT["JSON / CSV reports"]
    MQTT["Mosquitto broker<br/>subscribe-only"] -->|"allow-listed topics"| SVC
    FILES["SCADA logs / CSV datasets"] --> SVC
    NETWORK["Network flow records"] --> SVC
```

## Layering

| Layer | Components | Responsibility |
| --- | --- | --- |
| Presentation | `templates/`, `static/js/app.js`, `static/css/app.css`, `apps/dashboard/` | Render KPI cards, topology graph, charts, asset/finding/incident tables; expose `/health/` |
| Transport | `gridshield/urls.py`, DRF viewsets/APIViews, token and session auth | Route requests, authenticate, authorize by role, paginate, filter |
| Domain | `apps/*/services.py` | Validate and normalize inputs, create records, run rules, deduplicate findings |
| Detection | `apps/sensors/anomaly.py`, `apps/ai/ml.py`, rule engines in `scada`, `mqtt`, `network` | Isolation Forest, Random Forest scoring, threshold and relationship rules |
| Orchestration | `apps/ai/services.py`, `apps/incidents/services.py`, `apps/reports/services.py` | Findings to detections to incidents to reports |
| Persistence | Django ORM, migrations, `AuditLog` signals, `datasets/models/` | Durable domain state, audit trail, trained artifacts |
| Infrastructure | Gunicorn, WhiteNoise, Celery, Redis, PostgreSQL/SQLite, Mosquitto | Runtime, static assets, background jobs, storage, read-only messaging |

## Ingestion to detection pipeline

```mermaid
flowchart LR
    subgraph INPUT["Inputs"]
        A["Synthetic CSV datasets<br/>seed_demo"]
        B["Sensor simulator<br/>POST /api/sensors/simulate/"]
        C["SCADA ingest<br/>text / file / JSON"]
        D["MQTT ingest or listener<br/>allow-listed topics"]
        E["Network ingest or simulator"]
    end

    A --> V["Validation and normalization<br/>organization + asset resolution"]
    B --> V
    C --> V
    D --> V
    E --> V

    V --> R1["SCADA rules"]
    V --> R2["MQTT allow-list / schema / rate rules"]
    V --> R3["Network relationship / frequency rules"]
    V --> R4["Isolation Forest sensor analysis"]

    R1 --> F[("AnomalyFinding")]
    R2 --> F
    R3 --> F
    R4 --> F

    F --> RF["Random Forest risk scoring<br/>severity weight 65% + model 35%"]
    RF --> T[("ThreatDetection")]
    T -->|"risk score 70 or higher"| I[("SecurityIncident")]
    T --> DASH["Dashboard charts and alerts"]
    I --> DASH
    F --> DASH
    I --> WORK["Assign / note / resolve"]
    DASH --> REP["Report generation JSON / CSV"]
    F --> REP
    T --> REP
    I --> REP
```

### Simulation path

`python datasets/generate_synthetic_data.py` deterministically writes five CSV files: assets, sensor readings, SCADA events, MQTT messages and network events. `python manage.py seed_demo` reads those files, creates the `northwind-ops` organization and device groups, creates or updates assets and relationships, loads each telemetry stream through the same service functions used by the API, trains the classifier, runs all analyzers, opens incidents for high-risk detections and generates an overview report. The result is a coherent environment where finding evidence points at real assets and events.

The simulation endpoints (`POST /api/mqtt/simulate/`, `/api/sensors/simulate/`, `/api/network/simulate/`) produce additional data with seeded random generators and optional injected anomalies. This makes demonstrations repeatable without touching live equipment.

### SCADA path

`POST /api/scada/ingest/` accepts plain-text log lines, JSON objects/arrays, JSON Lines or CSV. `apps/scada/services.py` parses timestamps with Django's `parse_datetime` and `dateutil`, normalizes asset identifiers and event types, and records an `SCADAImport` with record and finding counts. Analysis of the last 24 hours creates findings for critical severity, bursts of more than six identical events within 30 minutes and setpoint changes outside 06:00–20:00 UTC.

### MQTT path

```mermaid
sequenceDiagram
    participant P as Publisher (external)
    participant B as Mosquitto
    participant L as mqtt_listen (opt-in)
    participant S as MQTT services
    participant DB as Database
    participant A as AI orchestration

    P->>B: publish telemetry (GridShield never publishes)
    B->>L: deliver subscribed allow-listed topic
    L->>S: ingest_mqtt_message(payload, topic, qos, retained)
    S->>S: topic allow-list + JSON schema + finite value checks
    S->>DB: MQTTMessage + MQTTTopicActivity
    alt unauthorized topic, invalid payload or abnormal rate
        S->>DB: AnomalyFinding (kind=mqtt)
    end
    Note over L,B: Listener uses SUBSCRIBE only; no control commands
    S->>A: later analysis via POST /api/ai/analyze/
    A->>DB: ThreatDetection and optional SecurityIncident
```

Live listening requires `GRIDSHIELD_ENABLE_MQTT=true`; the management command otherwise raises a command error. Topics come from `GRIDSHIELD_MQTT_TOPICS` plus enabled `MQTTSubscription` rows. `topic_matches` supports MQTT `+` and `#` wildcards. The `paho-mqtt` client sets TLS and credentials when configured, subscribes at QoS 0 and calls the same ingestion service as the API. Payloads must be JSON objects containing at least one recognized monitoring field (`metric`, `value`, `unit`, `status`, `state`, `asset_id`, `timestamp`, `sequence`).

### Network path

`POST /api/network/ingest/` resolves source and destination assets by `asset_id` or name, parses optional timestamps and stores `NetworkEvent` rows. Analysis groups events by asset pair over 24 hours, compares each pair's volume against the average and checks whether the pair has a recorded `AssetRelationship`. Findings are raised for high-frequency pairs and for communication that crosses zone or device-group boundaries without a recorded relationship.

### Sensor path

Readings are stored per organization, asset, metric and timestamp with `update_or_create`, so re-running a simulation does not duplicate identical samples. Analysis requires at least five numeric readings for a series. Features are the raw value, rolling mean, rolling standard deviation, absolute delta and hour. Isolation Forest flags outliers; each outlier is enriched with a rolling z-score, a delta threshold and an off-hours reason, then stored as a deduplicated finding.

## Detection and response state flow

```mermaid
stateDiagram-v2
    [*] --> RawData: ingest / simulate
    RawData --> Finding: rule engine or IsolationForest
    Finding --> Investigating: acknowledge / assign
    Finding --> Resolved: resolve
    Finding --> FalsePositive: analyst review
    Finding --> Detection: Random Forest scoring
    Detection --> Incident: risk score 70 or higher
    Incident --> Assigned: assign
    Assigned --> Investigating: analyst work
    Investigating --> Contained: mitigation recorded
    Contained --> Resolved: resolve endpoint
    Resolved --> Closed: closure

    note right of Assigned
        IncidentNote records attach at any stage
    end note
```

Findings use `open`, `investigating`, `resolved`, `false_positive`. Detections use `open`, `investigating`, `resolved`. Incidents use `new`, `assigned`, `investigating`, `contained`, `resolved`, `closed`. Assignment records are deactivated rather than deleted when a new owner is assigned; notes are append-only.

## Async execution

Celery is configured in `gridshield/celery.py` with Redis as broker and result backend, and tasks are autodiscovered across all apps. Available shared tasks:

- `apps.sensors.tasks.generate_sensor_data_task(organization_id, hours, interval_minutes)`
- `apps.sensors.tasks.analyze_sensor_data_task(organization_id)`
- `apps.mqtt.tasks.simulate_mqtt_traffic_task(organization_id, count)`
- `apps.mqtt.tasks.analyze_mqtt_activity_task(organization_id)`
- `apps.network.tasks.simulate_network_traffic_task(organization_id, count)`
- `apps.network.tasks.analyze_network_events_task(organization_id)`

The REST endpoints call domain services directly, so Redis and Celery are not required for simulation-only installations. In Docker they run as the `celery` service and are useful for scheduled or long-running analysis. `GRIDSHIELD_CELERY_TASK_ALWAYS_EAGER=true` executes tasks inline for debugging.

## Cross-cutting concerns

- **Organization scoping**: most querysets filter by the user's organization for non-admin roles. Ingest/analysis endpoints resolve the organization from query parameter, body, user or first available organization.
- **Permissions**: `IsViewerOrReadOnly`, `IsAnalystOrAdmin` and `IsAdmin` map roles to read/write capability; dashboard pages use `LoginRequiredMixin`.
- **Audit**: `AuditContextMiddleware` captures the current user and IP; signals on 19 models write `AuditLog` rows with sensitive fields redacted by `apps.core.utils.sanitize`.
- **Static assets**: WhiteNoise serves collected files; the dashboard loads Three.js, GSAP and Chart.js from CDNs in `templates/base.html`. There is no Bootstrap.
- **Health and mode reporting**: `/health/` reports mode, MQTT enablement and organization counts; the sidebar shows the same state to operators.
- **Safety boundary**: there is no MQTT publish path and no actuator command interface. Every analyzer produces advisory records only.
