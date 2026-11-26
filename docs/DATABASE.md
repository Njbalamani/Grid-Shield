# GridShield database reference

GridShield stores all domain state in a relational database. Local development uses SQLite (`db.sqlite3`) by default; Docker and production use PostgreSQL. Migrations live beside each app under `apps/<app>/migrations/`.

## Entity relationship diagram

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
        timestamp last_seen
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
        text raw_data
        varchar source
        varchar data_source
    }
    SCADAImport {
        bigint id PK
        bigint organization_id FK
        bigint imported_by_id FK
        varchar file_name
        varchar source_type
        int records_count
        int anomalies_count
        varchar status
        jsonb summary
    }
    MQTTMessage {
        bigint id PK
        bigint organization_id FK
        bigint asset_id FK
        varchar topic
        jsonb payload
        text payload_text
        int qos
        boolean retained
        varchar broker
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
        timestamp last_seen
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
        float duration_ms
        timestamp timestamp
        varchar data_source
    }
    AnomalyFinding {
        bigint id PK
        bigint organization_id FK
        bigint asset_id FK
        varchar kind
        varchar severity
        varchar title
        text description
        varchar detector
        float score
        jsonb evidence
        text recommendation
        varchar status
        timestamp detected_at
    }
    ThreatDetection {
        bigint id PK
        bigint organization_id FK
        bigint finding_id FK
        bigint asset_id FK
        varchar title
        varchar category
        int risk_score
        float confidence
        varchar model_name
        jsonb features
        text explanation
        varchar status
        timestamp detected_at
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
        jsonb parameters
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
        text recommendations
        timestamp resolved_at
    }
    IncidentAssignment {
        bigint id PK
        bigint incident_id FK
        bigint assigned_to_id FK
        bigint assigned_by_id FK
        boolean active
        text notes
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
        jsonb summary
        timestamp generated_at
    }
```

## Table inventory

All models use `BigAutoField` primary keys and timezone-aware `DateTimeField` values (`USE_TZ=True`, `TIME_ZONE=UTC`).

| Table (app) | Purpose | Key fields |
| --- | --- | --- |
| `core_organization` | Tenant/root scope for all operational data | `name` unique, `slug` unique, `industry`, `description` |
| `accounts_user` | Custom `AbstractUser` with role and organization | `role` (`admin`/`analyst`/`viewer`), `organization`, `phone` |
| `core_auditlog` | Create/update/delete audit trail | `user`, `action`, `content_type_label`, `object_id`, `details` JSON, `ip_address` |
| `assets_devicegroup` | Asset grouping and hierarchy | `organization`, `name`, `slug`, `category`, `zone`, `parent` |
| `assets_industrialasset` | OT device inventory | `asset_id` unique, `asset_type`, `protocol`, `health_status`, `zone`, `is_active`, `is_simulated`, `data_source`, `last_seen`, `position_x/y/z`, `metadata` |
| `assets_assetrelationship` | Directed device topology | `source`, `target`, `relationship_type`, `evidence` |
| `sensors_sensorreading` | Time-series sensor samples | `organization`, `asset`, `metric`, `value`, `unit`, `timestamp`, `data_source`, `is_simulated` |
| `scada_scadaevent` | Normalized SCADA events | `event_id`, `timestamp`, `event_type`, `severity`, `value`, `message`, `raw_data`, `source` |
| `scada_scadaimport` | Import batch audit | `file_name`, `source_type`, `imported_by`, `records_count`, `anomalies_count`, `status`, `summary` |
| `mqtt_mqttmessage` | Captured MQTT messages | `topic`, `payload` JSON, `payload_text`, `qos`, `retained`, `broker`, `received_at`, `is_authorized`, `data_source` |
| `mqtt_mqtttopicactivity` | Per-topic rate baselines | `topic`, `message_count`, `baseline_rate`, `current_rate`, `anomaly_score`, `last_seen` |
| `mqtt_mqttsubscription` | Enabled topic allow-list additions | `topic`, `enabled` |
| `network_networkevent` | Industrial network flows | `source_asset`, `destination_asset`, `protocol`, ports, `bytes_sent`, `bytes_received`, `duration_ms`, `timestamp` |
| `ai_anomalyfinding` | Detection results from rules and ML | `kind`, `severity`, `title`, `detector`, `score`, `evidence`, `recommendation`, `status`, `detected_at` |
| `ai_threatdetection` | Risk-scored escalation of findings | `finding`, `asset`, `category`, `risk_score`, `confidence`, `model_name`, `features`, `explanation`, `status` |
| `ai_modelperformance` | Training run metrics (global, not per organization) | `model_name`, `model_type`, `dataset_size`, `accuracy`, `precision`, `recall`, `f1_score`, `trained_at`, `parameters` |
| `incidents_securityincident` | Security incident record | `finding`, `detection`, `asset`, `severity`, `status`, `category`, `recommendations`, `resolved_at` |
| `incidents_incidentassignment` | Active/historical owners | `incident`, `assigned_to`, `assigned_by`, `active`, `notes` |
| `incidents_incidentnote` | Append-only investigation notes | `incident`, `author`, `note` |
| `reports_report` | Generated JSON/CSV reports | `kind`, `format`, `status`, `content`, `summary`, `generated_at` |

## Constraints and uniqueness

| Table | Rule |
| --- | --- |
| `core_organization` | `name` and `slug` are unique |
| `assets_devicegroup` | `organization + name` unique (`gridshield_group_org_name_unique`) |
| `assets_industrialasset` | `asset_id` unique |
| `assets_assetrelationship` | `source + target + relationship_type` unique (`gridshield_asset_relationship_unique`) |
| `mqtt_mqtttopicactivity` | `organization + topic` unique (`gridshield_topic_activity_unique`) |
| `mqtt_mqttsubscription` | `organization + topic` unique (`gridshield_mqtt_subscription_unique`) |

Deletion behavior: most child rows use `CASCADE` from `Organization`; asset pointers on events, findings, detections and incidents use `SET_NULL` so history survives asset removal. User pointers use `SET_NULL` where audit history must be retained.

## Index notes

Declared indexes are chosen to support organization-scoped lists and time-ordered dashboards.

| Table | Indexed fields |
| --- | --- |
| `accounts_user` | `role`; `organization + role` (plus `role` declared on the field) |
| `core_organization` | `slug`, `created_at` |
| `core_auditlog` | `action`; `content_type_label`; `object_id`; `created_at`; `action + created_at`; `content_type_label + object_id`; `user + created_at` |
| `assets_devicegroup` | `category`, `zone`, `organization + category` |
| `assets_industrialasset` | `asset_type`, `zone`, `health_status`, `is_active`, `data_source`, `last_seen`; `organization + asset_type`; `device_group + health_status`; `zone + health_status`; `is_active + data_source` |
| `sensors_sensorreading` | `metric`, `timestamp`, `data_source`; `organization + timestamp`; `asset + metric + timestamp`; `metric + timestamp` |
| `scada_scadaevent` | `event_id`, `timestamp`, `event_type`, `severity`, `source`, `data_source`; `organization + timestamp`; `asset + timestamp`; `event_type + severity` |
| `scada_scadaimport` | `status` |
| `mqtt_mqttmessage` | `topic`, `received_at`, `data_source`, `is_authorized`; `organization + received_at`; `topic + received_at`; `asset + received_at` |
| `mqtt_mqtttopicactivity` | `organization + anomaly_score` |
| `network_networkevent` | `protocol`, `timestamp`, `data_source`; `organization + timestamp`; `source_asset + destination_asset + timestamp`; `protocol + timestamp` |
| `ai_anomalyfinding` | `kind`, `severity`, `status`, `detected_at`; `organization + status`; `kind + severity`; `severity + detected_at` |
| `ai_threatdetection` | `category`, `risk_score`, `status`, `detected_at`; `organization + status`; `risk_score + detected_at` |
| `ai_modelperformance` | `trained_at`; `model_name + trained_at` |
| `incidents_securityincident` | `severity`, `status`, `category`; `organization + status`; `severity + status` |
| `incidents_incidentassignment` | `active`; `incident + active` |
| `incidents_incidentnote` | `created_at` |
| `reports_report` | `kind`, `status`, `created_at`; `organization + kind` |

Foreign keys are indexed by Django automatically. Dashboard queries additionally benefit from the `created_at` descending ordering declared in each model's `Meta.ordering`.

## Database selection

| Setting | SQLite default | PostgreSQL |
| --- | --- | --- |
| `GRIDSHIELD_DB_ENGINE` | `django.db.backends.sqlite3` | `django.db.backends.postgresql` |
| `GRIDSHIELD_DB_NAME` | `db.sqlite3` (relative to project root) | database name |
| Host / port | unused | `GRIDSHIELD_DB_HOST`, `GRIDSHIELD_DB_PORT` |
| Credentials | unused | `GRIDSHIELD_DB_USER`, `GRIDSHIELD_DB_PASSWORD` |
| Connection handling | `timeout: 20` | `CONN_MAX_AGE` from `GRIDSHIELD_DB_CONN_MAX_AGE` (default 60) |
| TLS | n/a | `OPTIONS.sslmode` from `GRIDSHIELD_DB_SSLMODE` (default `prefer`) |

SQLite is suitable for a single-workstation demo. Use PostgreSQL whenever multiple processes (Gunicorn workers, Celery workers, management commands) write concurrently.

## Lifecycle and maintenance

- Create schema changes with `python manage.py makemigrations` and apply with `python manage.py migrate`.
- `python datasets/generate_synthetic_data.py` rewrites CSV source data; `python manage.py seed_demo --force` rebuilds demo rows.
- `datasets/models/event_classifier.joblib` is a generated artifact, not a database table; it is excluded by `.gitignore` and recreated by training.
- `AuditLog` rows are written automatically by signals for 19 models; sensitive keys (`password`, `token`, `secret`, `credential`, `authorization`, `api_key`, `private_key`) are redacted.
- Findings and detections are deduplicated in services rather than by database constraints, so re-analysis is idempotent.
- Back up the database and, if you want reproducible scoring without retraining, `datasets/models/`.
