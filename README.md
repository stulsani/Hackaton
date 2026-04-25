# Flight Design Co. Ops Hub

A hackathon-style **operations dashboard** for a small creative studio: projects, clients, invoices (including partial payments), tasks, time log, **client health scores**, **AI insights**, an **Ops Assistant** (quick prompts + plain-language invoice queries), and workflow automation examples. Data is stored in **SQLite** and served with **Flask**.

## Features

- **Overview** — KPIs (revenue, outstanding AR, active project count)
- **AI & Assistant** — risk scores, follow-up draft templates, `/api/assistant` with NL-style invoice filters (e.g. overdue balance and days)
- **Client health** — Healthy / At Risk / Critical with reasons and suggested actions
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
| Data | SQLite (`ops_hub.db`, auto-created on startup) |
| Production server | Gunicorn (see `Procfile`) |

## Requirements

- Python **3.8+** (tested with 3.8+)

## Run locally

```bash
cd Coding-Projects
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python3 main.py
```

Open **http://127.0.0.1:5000** (Flask default port).

The app calls `initialize_db()` on import, which creates `ops_hub.db` next to `main.py` and seeds demo data if tables are empty or need refresh.

## API

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/` | Dashboard HTML |
| `POST` | `/api/assistant` | JSON body: `{ "message": "..." }` or `{ "prompt_id": "focus_today" }` — returns `{ "answer": "..." }` |

## Put the project on GitHub

1. Create a **new empty repository** on GitHub (no README if you want to avoid merge noise), copy the remote URL.

2. In this folder:

```bash
git init
git add main.py requirements.txt Procfile README.md templates/ static/ .gitignore
git commit -m "Initial commit: Flight Design Co. Ops Hub"
git branch -M main
git remote add origin https://github.com/YOUR_USER/YOUR_REPO.git
git push -u origin main
```

Do **not** commit `.venv/` or local `ops_hub.db` (they are in `.gitignore`). The live app will create its own database on first boot.

## Live site (not only local)

Your Flask app must run on a **host that keeps a process online** and exposes **HTTPS + a public URL**. Common free/low-friction options:

### Option A — [Render](https://render.com) (simple)

1. Push the repo to GitHub.
2. Render → **New +** → **Web Service** → connect the repo.
3. Settings:
   - **Runtime**: Python 3
   - **Build command**: `pip install -r requirements.txt`
   - **Start command**: `gunicorn main:app --bind 0.0.0.0:$PORT`  
     (or rely on the `Procfile` if Render detects it)
4. Deploy. Render gives you a URL like `https://your-app.onrender.com`.

**Note:** Free tier spins down when idle; first request after sleep can be slow.

### Option B — [Railway](https://railway.app) / [Fly.io](https://fly.io)

Same idea: connect GitHub, set start command to Gunicorn, set `PORT` from the platform.

### Option C — [PythonAnywhere](https://www.pythonanywhere.com)

Upload code or pull from Git; configure a WSGI file pointing at `main.app`; good for demos, different UI for config.

### Production checklist (any host)

- Use **Gunicorn** (already in `requirements.txt` + `Procfile`), not `app.run(debug=True)` in production.
- Set **`PORT`** from the environment (Render/Railway inject it; Gunicorn `--bind 0.0.0.0:$PORT`).
- **`initialize_db()`** runs on import so the first request works without a separate migration step (fine for this POC).

## Project layout

```
main.py              # Flask app, SQLite, assistant logic, client health
requirements.txt
Procfile             # Gunicorn for PaaS
templates/index.html
static/styles.css
static/app.js
```

## License

Use for demos / hackathons; add a license file if you open-source formally.
