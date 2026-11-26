# Grid-Shield

**AI-powered industrial control system, SCADA and smart grid security monitoring platform**

**Repository:** <https://github.com/Njbalamani/Grid-Shield><br>
**Author:** n j bala manikantan

The complete Django project is deployed inside the [`Grid-Shield/`](Grid-Shield/README.md) folder in this repository. This layout keeps the repository root clean while providing a folder named exactly `Grid-Shield` for the full application.

## Repository layout

```text
Grid-Shield/
├── README.md                         This landing guide
├── LICENSE                           MIT license, n j bala manikantan
├── .github/
│   └── workflows/
│       └── ci.yml                    CI for the nested project
└── Grid-Shield/                      Full Django project
    ├── manage.py
    ├── requirements.txt
    ├── apps/
    ├── docs/
    ├── datasets/
    ├── gridshield/
    ├── templates/
    └── static/
```

## Start here

Read the complete project guide: [`Grid-Shield/README.md`](Grid-Shield/README.md).

Documentation index: [`Grid-Shield/docs/README.md`](Grid-Shield/docs/README.md).

## Quick start

```powershell
git clone https://github.com/Njbalamani/Grid-Shield.git
Set-Location .\Grid-Shield\Grid-Shield
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py seed_demo
python manage.py test
python manage.py runserver
```

## Safety

Grid-Shield is monitoring-only. It uses synthetic data by default, never publishes control commands, and never writes to field devices. Live MQTT is opt-in and read-only.

## License

MIT License. Copyright (c) 2026 n j bala manikantan. See [`LICENSE`](LICENSE).
