# OpenVVVF ERP

Local development release of the OpenVVVF manufacturing operations and public build portal.
The current slice provides accounts, isolated workspaces, audit records, immutable release
imports, public release/BOM pages, and versioned C2 assembly-guide snapshots.

## Local setup

From the repository root:

```bash
.venv/bin/pip install -e Tools/ERP
.venv/bin/python Tools/ERP/manage.py migrate
.venv/bin/python Tools/ERP/manage.py import_release CHASSIS-C2-C
.venv/bin/python Tools/ERP/manage.py runserver 127.0.0.1:8010
```

Open `http://127.0.0.1:8010/`. Create a builder account with **Register**. Imported releases
remain private until a superuser or staff release manager publishes them. To create a local
administrator:

```bash
.venv/bin/python Tools/ERP/manage.py createsuperuser
```

Local development uses `Tools/ERP/db.sqlite3`. Set `ERP_DATABASE_URL` to a PostgreSQL URL and
install `Tools/ERP[postgres]` to use PostgreSQL instead. Production also requires a strong
`ERP_SECRET_KEY`, `ERP_DEBUG=false`, and an appropriate `ERP_ALLOWED_HOSTS` value.

## Tests

```bash
.venv/bin/python -m pytest Tools/ERP -q
```

Git remains authoritative for engineering data. The importer reads committed project data and
never writes back to `Data/`, `Docs/`, or the hardware repository.
