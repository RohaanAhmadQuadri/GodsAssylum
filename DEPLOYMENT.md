# GOD'S ASSYLUM — Production Deployment & Operations Guide

> **Not Everyone Belongs Here.**
> This guide covers environment configuration, database initialization, frontend/backend startup, Cloudflare Tunnel, firewall hardening, encrypted backups, and emergency administrator recovery.

---

## 1. Environment Variables

Create `backend/.env` (never commit real secrets to Git):

```env
SECRET_KEY=<generate-64-char-random-hex>
DATABASE_URL=sqlite:///./godsassylum.db
# For MySQL migration:
# DATABASE_URL=mysql+pymysql://<user>:<password>@127.0.0.1:3306/godsassylum
ENVIRONMENT=production
ALLOWED_ORIGINS=https://your-custom-domain.com
ADMIN_SETUP_KEY=<generate-strong-first-run-setup-key>
SESSION_COOKIE_NAME=ga_session
SESSION_MAX_AGE=86400
UPLOAD_DIR=./app/uploads
MAX_UPLOAD_SIZE_MB=10
```

Generate a 64-char hex secret with Python:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

---

## 2. Installation Instructions

### Backend
```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux:
# source venv/bin/activate
pip install -r requirements.txt
```

### Frontend
```bash
cd frontend
npm install
```

---

## 3. Database Initialization & Migrations

Initialize or upgrade the schema using Alembic:
```bash
cd backend
alembic upgrade head
```

---

## 4. Frontend Build & Backend Startup

### Build React Production Bundle
```bash
cd frontend
npm run build
```

### Start FastAPI Bound Strictly to Localhost
Never bind to `0.0.0.0` in production when running behind Cloudflare Tunnel:
```bash
cd backend
uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
```

---

## 5. Firewall Configuration

### Windows (PowerShell as Administrator)
```powershell
.\deploy\firewall-windows.ps1
```
This enforces default-deny inbound rules and explicitly blocks external TCP port `8000` and `3000`.

### Linux (UFW)
```bash
chmod +x ./deploy/firewall-linux.sh
sudo ./deploy/firewall-linux.sh
```
Do **not** create router port-forwarding rules for port `8000`.

---

## 6. Cloudflare Tunnel & Security Configuration

1. Authenticate `cloudflared` and create a tunnel:
   ```bash
   cloudflared tunnel login
   cloudflared tunnel create godsassylum
   cloudflared tunnel route dns godsassylum your-custom-domain.com
   ```
2. Copy [`deploy/cloudflared-config.yml`](file:///e:/projects/GodsAssylum/deploy/cloudflared-config.yml) to `~/.cloudflared/config.yml` and fill in your `<TUNNEL_UUID>` and `<YOUR_DOMAIN>`.
3. Run the tunnel:
   ```bash
   cloudflared tunnel run godsassylum
   ```
4. **Cloudflare Dashboard Settings** (enable features available on your plan):
   - **SSL/TLS**: Set mode to **Full (strict)**, enable **Always Use HTTPS**, and **Minimum TLS Version 1.2**.
   - **Security → WAF**: Enable Managed Rules and Bot Fight Mode (where available).
   - **Security → Rate Limiting**: Add rate-limit rules on `/api/auth/login`, `/api/auth/register`, and `/api/auth/admin-recovery`.
   - **Zero Trust / Access** (optional): Restrict `/admin` and `/api/admin/*` routes with an extra Cloudflare Access policy if desired.

---

## 7. Encrypted Database Backups & Restoration

Use [`backend/scripts/backup_db.py`](file:///e:/projects/GodsAssylum/backend/scripts/backup_db.py) (PBKDF2-SHA256 + AES/Fernet):

```bash
# Create an encrypted backup
python backend/scripts/backup_db.py backup --output ./backups/ga_$(date +%F).enc

# Verify backup decryption and SQLite PRAGMA integrity_check
python backend/scripts/backup_db.py verify --input ./backups/ga_2026-12-03.enc

# Restore to a target database file
python backend/scripts/backup_db.py restore --input ./backups/ga_2026-12-03.enc --output ./backend/godsassylum_restored.db
```

---

## 8. Administrator Emergency Recovery

### Option A: One-Time Recovery Code (Web UI)
Use one of the 10 recovery codes generated during setup/regeneration via the **Administrator recovery code** flow on the Login page (`POST /api/auth/admin-recovery`). Each code is invalidated immediately after use.

### Option B: Local Server-Console Recovery
If all recovery codes are lost, run directly on the host server console:
```bash
python backend/scripts/admin_console_recover.py --username <admin_username> --regenerate-codes
```
Add `--disable-mfa` if the administrator's TOTP device is also lost.
