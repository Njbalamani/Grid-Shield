# GridShield REST API reference

Base URL for local development: `http://127.0.0.1:8000`. All paths are relative to that origin.

## Conventions

- Authentication: `Authorization: Token <key>` (preferred for scripts) or a logged-in Django session (used by the dashboard).
- Public endpoints: `GET /api/`, `GET /api/schema/`, `POST /api/accounts/token/`, `GET /health/`, `GET /`, `GET /login/`, `GET /logout/`.
- Everything else requires an authenticated user. Roles are `admin`, `analyst`, `viewer`.
- List endpoints use DRF page-number pagination (50 per page): `count`, `next`, `previous`, `results`.
- Most list endpoints accept `?search=<text>` and `?ordering=<field>`; prefix a field with `-` for descending order.
- Admins may select the target organization with `?organization=<id>` or request body `organization`; analysts and viewers are always scoped to their own organization, and users without an organization have no target context.
- Validation errors return HTTP 400 with field-keyed arrays; permission failures return 403 `{"detail": "You do not have permission to perform this action."}`.
- Rate limits apply to token issuance and full analysis runs; exceeding them returns HTTP 429. Defaults are configurable with `GRIDSHIELD_TOKEN_THROTTLE_RATE` and `GRIDSHIELD_ANALYSIS_THROTTLE_RATE`.
- No endpoint sends control commands. MQTT endpoints record and analyze messages only.

### Role matrix

| Capability | viewer | analyst | admin |
| --- | --- | --- | --- |
| Read all authenticated resources | Yes | Yes | Yes |
| Create/update/delete assets, groups, relationships, readings, events, findings, detections, incidents, reports | No | Yes | Yes |
| Ingest, simulate and analyze endpoints | No | Yes | Yes |
| Finding/incident workflow actions | No | Yes | Yes |
| Create/update/delete users and organizations | No | No | Yes |

---

## Endpoint index

### Accounts and core

| Method | Path | Roles | Purpose |
| --- | --- | --- | --- |
| `GET` | `/api/` | Public | API index listing all endpoint groups |
| `GET` | `/api/schema/` | Public | OpenAPI schema in JSON or browsable format |
| `POST` | `/api/accounts/token/` | Public | Exchange username/password for an API token |
| `GET` | `/api/accounts/me/` | Any authenticated | Current identity, role, organization, mode, MQTT flag |
| `GET`, `POST` | `/api/accounts/users/` | Read: any; `POST`: admin | User collection |
| `GET`, `PUT`, `PATCH`, `DELETE` | `/api/accounts/users/{id}/` | Read: any; write: admin | User detail |
| `GET`, `POST` | `/api/accounts/organizations/` | Read: any; `POST`: admin | Organization collection |
| `GET`, `PUT`, `PATCH`, `DELETE` | `/api/accounts/organizations/{id}/` | Read: any; write: admin | Organization detail |
| `GET` | `/api/core/audit-logs/` | Admin only | Audit trail; filter with `action`, `content_type_label`, `user`, `date_from`, `date_to` |
| `GET` | `/api/core/audit-logs/{id}/` | Admin only | Single audit record |
| `GET` | `/api/search/` | Any authenticated | Search across assets, findings, incidents, reports, SCADA events and MQTT messages using `q` and optional `limit` |

### Assets

| Method | Path | Roles | Purpose |
| --- | --- | --- | --- |
| `GET`, `POST` | `/api/assets/assets/` | Read: any; write: analyst/admin | Industrial asset collection |
| `GET`, `PUT`, `PATCH`, `DELETE` | `/api/assets/assets/{id}/` | Read: any; write: analyst/admin | Asset detail |
| `GET` | `/api/assets/assets/summary/` | Any authenticated | Totals and health distribution |
| `GET` | `/api/assets/assets/graph/` | Any authenticated | Nodes and edges for the 3D topology |
| `GET` | `/api/assets/assets/risk/` | Any authenticated | Per-asset risk scores from active findings, detections and incidents |
| `GET`, `POST` | `/api/assets/device-groups/` | Read: any; write: analyst/admin | Device group collection |
| `GET`, `PUT`, `PATCH`, `DELETE` | `/api/assets/device-groups/{id}/` | Read: any; write: analyst/admin | Device group detail |
| `GET`, `POST` | `/api/assets/relationships/` | Read: any; write: analyst/admin | Asset relationship collection |
| `GET`, `PUT`, `PATCH`, `DELETE` | `/api/assets/relationships/{id}/` | Read: any; write: analyst/admin | Relationship detail |

### SCADA

| Method | Path | Roles | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/scada/ingest/` | Analyst/admin | Import SCADA text or an uploaded log file |
| `GET` | `/api/scada/events/` | Any authenticated | Normalized SCADA events |
| `GET`, `PUT`, `PATCH`, `DELETE` | `/api/scada/events/{id}/` | Read: any; write: analyst/admin | Event detail |
| `GET` | `/api/scada/imports/` | Any authenticated | Import audit records |

### MQTT

| Method | Path | Roles | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/mqtt/ingest/` | Analyst/admin | Record one MQTT message and evaluate allow-list/schema/rate rules |
| `POST` | `/api/mqtt/simulate/` | Analyst/admin | Generate simulated MQTT traffic |
| `GET` | `/api/mqtt/messages/` | Any authenticated | Captured messages |
| `GET` | `/api/mqtt/topics/` | Any authenticated | Per-topic activity and anomaly baselines |
| `GET`, `POST` | `/api/mqtt/subscriptions/` | Read: any; write: analyst/admin | Authorized topic subscriptions |

### Sensors

| Method | Path | Roles | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/sensors/simulate/` | Analyst/admin | Generate deterministic sensor readings |
| `POST` | `/api/sensors/analyze/` | Analyst/admin | Run Isolation Forest analysis for an organization |
| `GET` | `/api/sensors/readings/` | Any authenticated | Sensor readings |
| `GET` | `/api/sensors/readings/metrics/` | Any authenticated | Distinct metric names in use |

### Network

| Method | Path | Roles | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/network/ingest/` | Analyst/admin | Ingest one record or a `records` list |
| `POST` | `/api/network/simulate/` | Analyst/admin | Generate simulated flow events |
| `POST` | `/api/network/analyze/` | Analyst/admin | Run cross-zone and frequency rules |
| `GET` | `/api/network/events/` | Any authenticated | Flow events |

### AI

| Method | Path | Roles | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/ai/analyze/` | Analyst/admin | Run all analyzers, then threat detection |
| `GET`, `POST` | `/api/ai/findings/` | Read: any; write: analyst/admin | Anomaly findings |
| `POST` | `/api/ai/findings/{id}/acknowledge/` | Analyst/admin | Mark a finding `investigating` |
| `POST` | `/api/ai/findings/{id}/resolve/` | Analyst/admin | Mark a finding `resolved` |
| `GET` | `/api/ai/detections/` | Any authenticated | Risk-scored threat detections |
| `GET` | `/api/ai/models/` | Any authenticated | Model training/performance history |
| `GET` | `/api/ai/explain/` | Any authenticated | Ranked feature importances and latest training metrics |
| `GET` | `/api/ai/correlate/` | Any authenticated | Correlate active findings, detections and incidents with `window`, `minimum_signals` and `limit` |

### Incidents

| Method | Path | Roles | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/incidents/create/` | Analyst/admin | Create an incident manually |
| `GET`, `POST` | `/api/incidents/incidents/` | Read: any; write: analyst/admin | Incident collection |
| `POST` | `/api/incidents/incidents/{id}/assign/` | Analyst/admin | Assign the incident to a user |
| `POST` | `/api/incidents/incidents/{id}/note/` | Analyst/admin | Append an investigation note |
| `POST` | `/api/incidents/incidents/{id}/resolve/` | Analyst/admin | Resolve and timestamp the incident |
| `GET` | `/api/incidents/incidents/{id}/timeline/` | Any authenticated | Combined incident evidence, assignment, note and audit events |
| `GET` | `/api/incidents/assignments/` | Any authenticated | Assignment history |
| `GET` | `/api/incidents/notes/` | Any authenticated | Note history |

### Reports, dashboard and health

| Method | Path | Roles | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/reports/generate/` | Analyst/admin | Generate a report in JSON or CSV |
| `GET` | `/api/reports/reports/` | Any authenticated | Report collection |
| `GET` | `/api/reports/reports/{id}/download/` | Any authenticated | Download report content as an attachment |
| `GET` | `/health/` | Public | JSON health snapshot |
| `GET` | `/`, `/login/`, `/logout/` | Public | Landing page and session authentication |
| `GET` | `/dashboard/`, `/dashboard/assets/`, `/dashboard/findings/`, `/dashboard/incidents/` | Any authenticated session | Dashboard pages |

---

## Authentication

### `POST /api/accounts/token/`

Request:

```json
{
  "username": "analyst1",
  "password": "correct-horse-battery-staple"
}
```

Response `200 OK`:

```json
{
  "token": "9a1f0c2b7d4e5f6a8b9c0d1e2f3a4b5c6d7e8f90",
  "user_id": 2,
  "username": "analyst1",
  "role": "analyst",
  "mode": "simulation"
}
```

Invalid credentials return `401 Unauthorized` with `{"detail": "Invalid credentials."}`.

### `GET /api/accounts/me/`

Response `200 OK`:

```json
{
  "id": 2,
  "username": "analyst1",
  "role": "analyst",
  "organization": 1,
  "mode": "simulation",
  "mqtt_enabled": false
}
```

Use the token for all subsequent calls:

```bash
curl -H "Authorization: Token 9a1f0c2b7d4e5f6a8b9c0d1e2f3a4b5c6d7e8f90" \
  http://127.0.0.1:8000/api/accounts/me/
```

### Users and organizations

`POST /api/accounts/users/` (admin only):

```json
{
  "username": "viewer1",
  "email": "viewer1@example.invalid",
  "role": "viewer",
  "organization": 1,
  "password": "another-strong-passphrase"
}
```

Response `201 Created` contains `id`, `username`, `email`, `role`, `organization`, `organization_name`, `phone`, `is_active`, `created_at`; the password field is never returned. `POST /api/accounts/organizations/` accepts `name`, `slug`, `industry` and `description`.

---

## Assets

### `GET /api/assets/assets/`

Response `200 OK` (paginated):

```json
{
  "count": 12,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "organization": 1,
      "device_group": 1,
      "name": "Boiler PLC",
      "asset_id": "GRID-PLC-01",
      "asset_type": "plc",
      "vendor": "Siemens",
      "model": "S7-1500",
      "firmware": "3.1.2",
      "ip_address": null,
      "mac_address": "",
      "location": "",
      "zone": "Line A",
      "protocol": "s7",
      "health_status": "healthy",
      "is_active": true,
      "is_simulated": true,
      "data_source": "simulation",
      "last_seen": "2026-11-25T12:00:00Z",
      "position_x": -8.0,
      "position_y": 0.0,
      "position_z": 0.0,
      "metadata": {},
      "created_at": "2026-11-25T12:00:00Z",
      "updated_at": "2026-11-25T12:00:00Z"
    }
  ]
}
```

Supported query parameters: `?search=GRID-PLC`, `?ordering=-last_seen`.

`POST /api/assets/assets/` (analyst/admin) accepts the writable fields shown above, notably `organization`, `device_group`, `name`, `asset_id`, `asset_type`, `zone`, `protocol`, `health_status`, `is_active`, `is_simulated`, `data_source`, `position_x/y/z` and `metadata`.

### `GET /api/assets/assets/summary/`

```json
{
  "total": 12,
  "active": 11,
  "simulated": 12,
  "health": {
    "healthy": 7,
    "warning": 2,
    "critical": 1,
    "offline": 1,
    "unknown": 1
  }
}
```

### `GET /api/assets/assets/graph/`

```json
{
  "nodes": [
    {
      "id": 1,
      "asset_id": "GRID-PLC-01",
      "name": "Boiler PLC",
      "type": "plc",
      "health": "healthy",
      "zone": "Line A",
      "x": -8.0,
      "y": 0.0,
      "z": 0.0
    }
  ],
  "edges": [
    {"source": 1, "target": 2, "type": "linked_to"}
  ]
}
```

Device groups and relationships follow standard ModelViewSet semantics. A relationship `POST /api/assets/relationships/` body:

```json
{"source": 1, "target": 2, "relationship_type": "controls", "evidence": {"source": "operator"}}
```

---

## SCADA

### `POST /api/scada/ingest/`

Accepts multipart form data with a `file` (plain text, CSV or JSON log, up to `GRIDSHIELD_MAX_UPLOAD_MB`) or `application/json` with a `text` field.

```json
{"organization": 1, "text": "2026-11-25T08:15:00Z GRID-PLC-01 alarm CRITICAL 92.5 Boiler temperature high"}
```

Response `201 Created`:

```json
{"import_id": 3, "records": 1, "findings": 1}
```

The parser also accepts JSON arrays/objects, JSON Lines and CSV with a header containing `timestamp`, `time`, `event` or `asset`. Recognized event types include `startup`, `shutdown`, `alarm`, `acknowledgement`, `setpoint_change`, `state_change`, `communication` and `maintenance`.

`GET /api/scada/events/` returns paginated events with `id`, `event_id`, `timestamp`, `event_type`, `severity`, `value`, `message`, `asset`, `source`, `data_source`, `metadata`. Use `?search=critical` over `event_id`, `message` and `event_type`, and `?ordering=timestamp` or `?ordering=-severity`.

---

## MQTT

### `POST /api/mqtt/ingest/`

```json
{
  "topic": "gridshield/GRID-GW-01/telemetry",
  "payload": {"asset_id": "GRID-GW-01", "metric": "temperature", "value": 63.4, "unit": "C", "sequence": 42},
  "broker": "simulated-broker",
  "qos": 0,
  "retained": false,
  "organization": 1
}
```

Response `201 Created`:

```json
{"id": 421, "is_authorized": true}
```

Unauthorized topics still return `201 Created` but set `is_authorized` to `false` and create a high-severity finding. Invalid payload schemas create a medium-severity finding.

### `POST /api/mqtt/simulate/`

```json
{"count": 20, "include_anomaly": true, "organization": 1}
```

```json
{
  "messages_created": 20,
  "topics": [
    "gridshield/+/telemetry",
    "gridshield/+/status",
    "gridshield/+/events"
  ],
  "mode": "simulation"
}
```

`GET /api/mqtt/topics/` exposes `message_count`, `baseline_rate`, `current_rate`, `anomaly_score` and `last_seen` per topic. `GET /api/mqtt/messages/` returns `topic`, `payload`, `payload_text`, `qos`, `retained`, `broker`, `received_at`, `data_source` and `is_authorized`.

---

## Sensors

### `POST /api/sensors/simulate/`

```json
{"hours": 24, "interval_minutes": 15, "organization": 1}
```

```json
{"readings_created": 1344, "mode": "simulation"}
```

`POST /api/sensors/analyze/` takes the same organization selector and returns `{"findings_created": 2}`.

`GET /api/sensors/readings/metrics/` returns `{"metrics": ["temperature", "pressure", "voltage", "current", "vibration", "flow", "humidity"]}`.

---

## Network

### `POST /api/network/ingest/`

Single record:

```json
{
  "protocol": "modbus",
  "source": "GRID-PLC-01",
  "destination": "GRID-RTU-01",
  "source_port": 502,
  "destination_port": 502,
  "bytes_sent": 12000,
  "bytes_received": 3400,
  "duration_ms": 45.2,
  "timestamp": "2026-11-25T09:00:00Z"
}
```

Multiple records use `{"records": [ ... ]}`. Response `201 Created`:

```json
{"events_created": 1}
```

Invalid records (non-object entries) are skipped; the created count reflects only valid rows.

### `POST /api/network/simulate/`

```json
{"count": 50, "include_anomaly": true}
```

```json
{"events_created": 50, "mode": "simulation"}
```

`POST /api/network/analyze/` returns `{"findings_created": 1}`.

---

## AI

### `POST /api/ai/analyze/`

```json
{"organization": 1}
```

Response `200 OK`:

```json
{
  "analysis": {
    "sensor": 2,
    "scada": 3,
    "mqtt": 1,
    "network": 2
  },
  "detections_created": 4
}
```

The endpoint runs all four analyzers, converts open findings into threat detections and creates incidents for detections with risk score 70 or higher. Re-running is safe: duplicate findings and open detections are suppressed.

### `GET /api/ai/findings/`

```json
{
  "count": 8,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 12,
      "organization": 1,
      "asset": 4,
      "kind": "sensor",
      "severity": "critical",
      "title": "Temperature anomaly on Current Sensor",
      "description": "Isolation Forest flagged an unusual temperature reading. Contributing factors: rolling z-score 11.82, change 56.40 exceeded baseline 4.21.",
      "detector": "IsolationForest",
      "score": 11.82,
      "evidence": {
        "metric": "temperature",
        "value": 116.0,
        "rolling_mean": 62.1,
        "rolling_std": 4.6,
        "z_score": 11.82,
        "reasons": ["rolling z-score 11.82"]
      },
      "recommendation": "Correlate the reading with SCADA events and nearby device communications before any operational decision.",
      "status": "open",
      "detected_at": "2026-11-25T23:45:00Z",
      "created_at": "2026-11-25T23:46:00Z",
      "updated_at": "2026-11-25T23:46:00Z"
    }
  ]
}
```

Workflow actions: `POST /api/ai/findings/{id}/acknowledge/` returns `{"status": "investigating"}`; `POST /api/ai/findings/{id}/resolve/` returns `{"status": "resolved"}`.

### `GET /api/ai/detections/`

```json
{
  "count": 4,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 7,
      "organization": 1,
      "finding": 12,
      "asset": 4,
      "title": "Temperature anomaly on Current Sensor",
      "category": "sensor",
      "risk_score": 89,
      "confidence": 0.94,
      "model_name": "RandomForestClassifier",
      "features": {
        "hour": 23,
        "minute": 45,
        "severity_code": 3,
        "value": 11.82,
        "topic_length": 0,
        "payload_size": 412,
        "byte_volume": 0
      },
      "explanation": "Isolation Forest flagged an unusual temperature reading. Model confidence 0.94. Evidence: {...}",
      "status": "open",
      "detected_at": "2026-11-25T23:45:00Z",
      "created_at": "2026-11-25T23:46:00Z"
    }
  ]
}
```

### `GET /api/ai/models/`

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "model_name": "GridShield Event Classifier",
      "model_type": "RandomForestClassifier",
      "dataset_size": 511,
      "accuracy": 0.96,
      "precision": 0.95,
      "recall": 0.94,
      "f1_score": 0.94,
      "trained_at": "2026-11-25T12:00:00Z",
      "parameters": {"n_estimators": 80, "max_depth": 10, "class_weight": "balanced"}
    }
  ]
}
```

---

## Incidents

### `POST /api/incidents/create/`

```json
{
  "title": "Unusual gateway telemetry",
  "description": "Operator observed irregular gateway readings.",
  "severity": "high",
  "category": "mqtt",
  "organization": 1
}
```

Response `201 Created` includes `id`, `organization`, `title`, `description`, `severity`, `status` (`new`), `category`, `asset`, `finding`, `detection`, `created_by`, `assigned_to` (null), `recommendations`, `created_at`, `updated_at`, `resolved_at`.

### `POST /api/incidents/incidents/{id}/assign/`

```json
{"user_id": 3, "notes": "Assigning to the OT lead for review."}
```

```json
{
  "assignment": {
    "id": 4,
    "incident": 9,
    "assigned_to": 3,
    "assigned_by": 2,
    "active": true,
    "notes": "Assigning to the OT lead for review.",
    "assigned_at": "2026-11-25T13:00:00Z"
  },
  "status": "assigned"
}
```

An unknown `user_id` returns `404 Not Found` with `{"detail": "User not found."}`.

### `POST /api/incidents/incidents/{id}/note/`

```json
{"note": "Cross-checked with the shift log; no approved change recorded."}
```

```json
{
  "note": {
    "id": 11,
    "incident": 9,
    "author": 2,
    "note": "Cross-checked with the shift log; no approved change recorded.",
    "created_at": "2026-11-25T13:05:00Z"
  }
}
```

An empty note returns `400 Bad Request`.

### `POST /api/incidents/incidents/{id}/resolve/`

```json
{"status": "resolved", "resolved_at": "2026-11-25T14:20:00Z"}
```

---

## Reports

### `POST /api/reports/generate/`

```json
{"title": "Weekly OT security overview", "kind": "overview", "format": "json", "organization": 1}
```

Supported `kind` values: `overview`, `inventory`, `scada`, `mqtt`, `sensor`, `network`, `incident`, `ai_threats`. Supported formats: `json`, `csv`.

Response `201 Created`:

```json
{
  "id": 5,
  "organization": 1,
  "title": "Weekly OT security overview",
  "kind": "overview",
  "format": "json",
  "status": "ready",
  "created_by": 2,
  "summary": {"sections": ["organization", "generated_at", "assets", "sensor_readings", "scada_events", "mqtt_messages", "network_events", "open_findings", "threat_detections", "critical_incidents"], "bytes": 512},
  "generated_at": "2026-11-25T14:30:00Z",
  "created_at": "2026-11-25T14:30:00Z"
}
```

### `GET /api/reports/reports/{id}/download/`

Returns the stored content with `Content-Type: application/json` or `text/csv` and a `Content-Disposition` attachment header such as `attachment; filename="gridshield-report-5.json"`.

---

## Dashboard and health endpoints

### `GET /health/`

Public, no authentication required:

```json
{
  "status": "ok",
  "mode": "simulation",
  "mqtt_live_enabled": false,
  "organization": "Northwind Industrial Operations",
  "assets": 12,
  "open_findings": 6,
  "open_incidents": 3
}
```

`GET /` serves the public landing page. `GET /login/` and `GET /logout/` manage the session. `GET /dashboard/`, `/dashboard/assets/`, `/dashboard/findings/` and `/dashboard/incidents/` require a logged-in session and redirect anonymous users to the login page.
