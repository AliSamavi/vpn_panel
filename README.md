# VPN Admin Panel (FastAPI + SQLite) - Scaffold

This is a scaffolded FastAPI project for a VPN admin panel (SQLite backend).
Features included:
- JWT-based admin auth (simple)
- CRUD for servers + per-server configs (openvpn_direct, openvpn_stunnel)
- Reporting online users
- Sending notifications (Firebase Admin SDK stub included)
- SQLite DB (local file `vpn_panel.db`)

## Quick start

1. Create a virtualenv and install requirements:
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and edit as needed.

3. Run the app:
```bash
uvicorn app.main:app --reload
```

4. Open docs: http://127.0.0.1:8000/docs

Notes:
- The firebase utility expects a service account JSON at the path set in FIREBASE_CRED env var.
- On first run the SQLite DB file (`vpn_panel.db`) will be created automatically.

