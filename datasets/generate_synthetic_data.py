import csv
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
RANDOM = random.Random(20261125)
ORGANIZATION_SLUG = "northwind-ops"

ASSETS = [
    ("GRID-PLC-01", "Boiler PLC", "plc", "Siemens", "S7-1500", "3.1.2", "Line A", "s7", "healthy", 1, 1, -8, 0, 0),
    ("GRID-PLC-02", "Line B PLC", "plc", "Allen Bradley", "CompactLogix", "2.8.1", "Line B", "ethernet_ip", "warning", 1, 1, -4, 0, 0),
    ("GRID-RTU-01", "Substation RTU", "rtu", "Schneider", "SCADAPack", "5.4.0", "Substation", "dnp3", "healthy", 1, 1, 0, 0, 0),
    ("GRID-HMI-01", "Operator HMI", "hmi", "Wonderware", "Intouch", "11.2", "Control Room", "opcua", "healthy", 1, 1, 4, 0, 0),
    ("GRID-SEN-01", "Temperature Sensor", "sensor", "Honeywell", "STT850", "1.7", "Line A", "modbus", "healthy", 1, 1, -8, -4, 0),
    ("GRID-SEN-02", "Pressure Sensor", "sensor", "Rosemount", "3051", "4.2", "Line A", "modbus", "warning", 1, 1, -6, -4, 0),
    ("GRID-SEN-03", "Voltage Sensor", "sensor", "ABB", "VQX", "2.0", "Substation", "modbus", "healthy", 1, 1, 0, -4, 0),
    ("GRID-SEN-04", "Current Sensor", "sensor", "ABB", "CQX", "2.0", "Substation", "modbus", "critical", 1, 1, 2, -4, 0),
    ("GRID-GW-01", "MQTT Gateway", "gateway", "Eclipse", "Kura", "5.0", "DMZ", "mqtt", "healthy", 1, 1, 6, -2, 0),
    ("GRID-SCADA-01", "SCADA Server", "scada_server", "AVEVA", "Historian", "2026R1", "Control Room", "opcua", "healthy", 1, 1, 8, 2, 0),
    ("GRID-SEN-05", "Flow Sensor", "sensor", "Endress", "Promag", "3.3", "Line B", "modbus", "offline", 0, 1, -4, -4, 0),
    ("GRID-GW-02", "Edge Gateway", "gateway", "Cisco", "IR1101", "17.9", "Line B", "mqtt", "unknown", 1, 1, -2, 2, 0),
]

METRICS = {
    "temperature": (62.0, 4.5, "C"),
    "pressure": (4.2, 0.35, "bar"),
    "voltage": (230.0, 6.0, "V"),
    "current": (18.0, 2.2, "A"),
    "vibration": (1.4, 0.3, "mm/s"),
}

GROUP_BY_TYPE = {
    "plc": ("PLC Controllers", "plc"),
    "rtu": ("Remote Terminal Units", "rtu"),
    "hmi": ("Operator Interfaces", "hmi"),
    "sensor": ("Industrial Sensors", "sensor"),
    "gateway": ("Edge Gateways", "gateway"),
    "scada_server": ("SCADA Servers", "scada_server"),
}


def write_csv(name, fieldnames, rows):
    path = BASE_DIR / name
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def timestamp(index, minutes=30):
    return (datetime(2026, 11, 25, tzinfo=timezone.utc) + timedelta(minutes=index * minutes)).isoformat()


def write_assets():
    rows = []
    for asset in ASSETS:
        asset_id, name, asset_type, vendor, model, firmware, zone, protocol, health, active, simulated, x, y, z = asset
        group_name, group_category = GROUP_BY_TYPE[asset_type]
        rows.append({
            "asset_id": asset_id,
            "name": name,
            "asset_type": asset_type,
            "vendor": vendor,
            "model": model,
            "firmware": firmware,
            "zone": zone,
            "protocol": protocol,
            "health_status": health,
            "is_active": active,
            "is_simulated": simulated,
            "data_source": "simulation",
            "position_x": x,
            "position_y": y,
            "position_z": z,
            "group_name": group_name,
            "group_category": group_category,
        })
    write_csv(
        "assets.csv",
        ["asset_id", "name", "asset_type", "vendor", "model", "firmware", "zone", "protocol", "health_status", "is_active", "is_simulated", "data_source", "position_x", "position_y", "position_z", "group_name", "group_category"],
        rows,
    )


def write_sensor_readings():
    rows = []
    index = 0
    for step in range(48):
        for asset in ASSETS:
            asset_id = asset[0]
            for metric_index, (metric, config) in enumerate(METRICS.items()):
                mean, std, unit = config
                value = RANDOM.gauss(mean, std)
                if asset_id == "GRID-SEN-04" and metric == "current" and step == 45:
                    value = mean + std * 14
                rows.append({
                    "timestamp": timestamp(index),
                    "asset_id": asset_id,
                    "metric": metric,
                    "value": round(value, 4),
                    "unit": unit,
                    "data_source": "simulation",
                })
                index += 1
    write_csv("sensor_readings.csv", ["timestamp", "asset_id", "metric", "value", "unit", "data_source"], rows)


def write_scada_events():
    rows = []
    event_types = ["startup", "state_change", "alarm", "setpoint_change", "communication", "maintenance"]
    severities = ["info", "info", "info", "warning", "critical"]
    for index in range(90):
        asset = ASSETS[index % len(ASSETS)]
        event_type = event_types[index % len(event_types)]
        severity = severities[index % len(severities)]
        rows.append({
            "timestamp": timestamp(index, 20),
            "event_id": f"SCADA-{index:04d}",
            "asset_id": asset[0],
            "event_type": event_type,
            "severity": severity,
            "value": round(RANDOM.uniform(0, 100), 2),
            "message": f"{event_type.replace('_', ' ')} observed on {asset[1]}",
            "source": "simulation",
        })
    write_csv("scada_events.csv", ["timestamp", "event_id", "asset_id", "event_type", "severity", "value", "message", "source"], rows)


def write_mqtt_messages():
    rows = []
    topics = ["gridshield/GRID-GW-01/telemetry", "gridshield/GRID-GW-02/status", "gridshield/GRID-RTU-01/events"]
    for index in range(120):
        topic = topics[index % len(topics)]
        asset_id = topic.split("/")[1]
        payload = json.dumps({
            "asset_id": asset_id,
            "metric": "temperature" if index % 2 == 0 else "pressure",
            "value": round(RANDOM.gauss(62, 5), 3),
            "unit": "C",
            "sequence": index,
        }, separators=(",", ":"))
        rows.append({
            "timestamp": timestamp(index, 10),
            "topic": topic,
            "asset_id": asset_id,
            "payload": payload,
            "data_source": "simulation",
            "qos": 0,
            "retained": 0,
        })
    write_csv("mqtt_messages.csv", ["timestamp", "topic", "asset_id", "payload", "data_source", "qos", "retained"], rows)


def write_network_events():
    rows = []
    protocols = ["modbus", "tcp", "mqtt", "opcua"]
    for index in range(140):
        source = ASSETS[index % len(ASSETS)][0]
        destination = ASSETS[(index + 1) % len(ASSETS)][0]
        bytes_sent = int(RANDOM.uniform(200, 9000))
        if index >= 128:
            bytes_sent = int(RANDOM.uniform(900000, 1800000))
        rows.append({
            "timestamp": timestamp(index, 12),
            "source_asset": source,
            "destination_asset": destination,
            "protocol": protocols[index % len(protocols)],
            "source_port": 502 if protocols[index % len(protocols)] == "modbus" else 40000 + index,
            "destination_port": 502 if protocols[index % len(protocols)] == "modbus" else 443,
            "bytes_sent": bytes_sent,
            "bytes_received": int(RANDOM.uniform(100, 5000)),
            "duration_ms": round(RANDOM.uniform(5, 300), 2),
            "data_source": "simulation",
        })
    write_csv("network_events.csv", ["timestamp", "source_asset", "destination_asset", "protocol", "source_port", "destination_port", "bytes_sent", "bytes_received", "duration_ms", "data_source"], rows)


def main():
    write_assets()
    write_sensor_readings()
    write_scada_events()
    write_mqtt_messages()
    write_network_events()
    print("Generated GridShield synthetic datasets in", BASE_DIR)


if __name__ == "__main__":
    main()
