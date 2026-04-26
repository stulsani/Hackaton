# OpsPilot

**OpsPilot** is a hackathon-style **operations dashboard** for small creative studios and agencies: projects, clients, invoices (including partial payments), tasks, time log, **client health scores**, **AI insights**, an **Ops Assistant** (quick prompts + plain-language invoice queries), and workflow automation examples. Data is stored in **SQLite** and served with **Flask**.

The **demo is meant to run on your laptop** (see below). Present from **http://127.0.0.1:5000**.

## Features

- **Overview** — KPIs (revenue, outstanding AR, active project count)
- **AI & Assistant** — risk scores, follow-up draft templates, `/api/assistant` with NL-style invoice filters (e.g. overdue balance and days)
- **Client health** — Healthy / At Risk / Critical with reasons and suggested actions; **rules loaded from JSON** per profile
- **Two demo profiles** — Use **Demo profile** in the header to switch:
  - **Balanced rules (sample studio)** — original-style seed data + `config/health_balanced.json`
  - **Stricter rules (North Loop Collective)** — alternate roster + invoices + `config/health_strict.json` (flags risk earlier)
- **Projects** — Budget, progress, billing status, phase
- **Clients & Invoices** — Filters, client search, partial payments, balance due, days overdue
- **Tasks** — Priority sort
- **Time** — Sample time entries
- **Workflow feed** — Example triggers (invoice sent → follow-up; payment → phase unlock)

## Tech stack

| Layer | Choice |
|--------|--------|
| Backend | Python 3, Flask |
| Templates | Jinja2, HTML |
| Frontend behavior | Vanilla JS (`fetch` to assistant API) |
| Data | SQLite — one file per profile (`ops_balanced.db`, `ops_strict.db`), seeded on startup |
| Health config | `config/health_balanced.json`, `config/health_strict.json` |
| Optional production | Gunicorn (see `Procfile` if you deploy later) |

## Requirements

- Python **3.8+**

## Run locally (demo)

```bash
cd Coding-Projects
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python3 main.py
```

Open **http://127.0.0.1:5000**. Use the **Demo profile** dropdown to switch configurations (stored in cookie `ops_agency`).

On import, the app seeds **both** SQLite databases. Edit the JSON files under `config/` to tune how client health scores behave for each profile.

## API

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/` | Dashboard HTML |
| `POST` | `/api/assistant` | JSON body: `{ "message": "..." }` or `{ "prompt_id": "focus_today" }` — returns `{ "answer": "..." }` |
| `POST` | `/api/agency` | JSON body: `{ "agency_id": "balanced" \| "strict" }` — sets cookie and switches DB + health config |

## GitHub (optional)

```bash
git add main.py requirements.txt Procfile README.md templates/ static/ config/ .gitignore
git commit -m "OpsPilot demo"
git remote add origin https://github.com/YOUR_USER/YOUR_REPO.git
git push -u origin main
```

Do **not** commit `.venv/` or local **`*.db`** files (in `.gitignore`).

## Project layout

```
main.py              # Flask app, SQLite, assistant, client health
config/              # health_balanced.json, health_strict.json
requirements.txt
Procfile             # Optional: gunicorn for a hosted deploy later
templates/index.html
static/styles.css
static/app.js
```

## License

Use for demos / hackathons; add a license file if you open-source formally.
