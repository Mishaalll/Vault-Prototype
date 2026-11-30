# 2-16 Password Vault Prototype

A learning prototype for encrypted secrets, access control, audit logging, and recovery planning.

---

## Tech Stack

| Layer    | Technology          |
|----------|---------------------|
| Backend  | Python 3.12 + Flask |
| Database | PostgreSQL 16       |
| Frontend | HTML + Bootstrap 5  |
| Runtime  | Docker + Compose    |

---

## How to Run

### 1. Clone the repository
```bash
git clone <your-repo-url>
cd 2-16_parolu-glabatuves-prototips
```

### 2. Start with Docker
```bash
cd 04_docker
docker compose -f 2-16_docker-compose.yml up -d --build
```

### 3. Open in browser
```
http://localhost:5000
```

### Demo accounts
| Email               | Password  | Role  |
|---------------------|-----------|-------|
| admin@vault.demo    | admin123  | Admin |
| user@vault.demo     | user123   | User  |
| guest@vault.demo    | guest123  | Guest |

---

## Docker Commands

```bash
# Start
docker compose -f 2-16_docker-compose.yml up -d --build

# Check status
docker compose -f 2-16_docker-compose.yml ps

# View logs
docker compose -f 2-16_docker-compose.yml logs -f

# Stop
docker compose -f 2-16_docker-compose.yml down

# Reset database (deletes all data)
docker compose -f 2-16_docker-compose.yml down -v
docker compose -f 2-16_docker-compose.yml up -d --build
```

---

## Project Structure

```
2-16_parolu-glabatuves-prototips/
├── backend/
│   ├── Dockerfile
│   ├── entrypoint.sh
│   ├── requirements.txt
│   └── seed.py
├── config/
│   ├── schema.sql
│   ├── seed.sql
│   └── .env.example
├── src/
│   ├── app.py
│   └── templates/
│       ├── base.html
│       ├── login.html
│       ├── public.html
│       ├── dashboard.html
│       ├── secrets_list.html
│       ├── secret_detail.html
│       ├── secret_form.html
│       ├── admin_users.html
│       ├── admin_user_form.html
│       └── admin_audit.html
├── 04_docker/
│   └── 2-16_docker-compose.yml
├── tests/
│   └── test_cases.md
├── .gitignore
└── README.md
```

---

## Features

-Encrypted secrets (XOR + Base64 – learning prototype)
-Three user roles: Admin, User, Guest
-Create / Edit / Archive / Delete secrets
-Search and filter by title, category, status
-Detail page with reveal/copy secret value
-Dashboard with stats and recent activity
-Audit log (who did what and when)
-Input validation with error messages
-Empty-state messages
-created_at / updated_at on all records
-Docker Compose one-command startup
-PostgreSQL with auto schema + seed data

---

## Database Schema

See `config/schema.sql` for full schema.

**Tables:**
- `users` – accounts with roles
- `secrets` – encrypted secret records
- `audit_logs` – every action recorded

---

## Known Issues / Limitations

- XOR encryption is for learning only – not production-safe
- No HTTPS (local dev only)
- No password reset flow
