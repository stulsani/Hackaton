import json
import re
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from flask import Flask, has_request_context, jsonify, render_template, request

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
CONFIG_DIR = BASE_DIR / "config"
AGENCY_COOKIE = "ops_agency"
DEFAULT_AGENCY = "balanced"

AGENCIES = {
    "balanced": {
        "label": "Balanced rules (sample studio)",
        "browser_title": "Balanced profile",
        "studio_name": "OpsPilot",
        "db_filename": "ops_balanced.db",
        "health_config": "health_balanced.json",
        "monthly_revenue_display": "$42,300",
    },
    "strict": {
        "label": "Stricter rules (North Loop Collective)",
        "browser_title": "Strict profile",
        "studio_name": "OpsPilot",
        "db_filename": "ops_strict.db",
        "health_config": "health_strict.json",
        "monthly_revenue_display": "$51,200",
    },
}

SEED_PROJECTS = [
    ("Blue Peak Rebrand", "Blue Peak", "$12,000", "$8,400", 70, "On Track", "Design"),
    ("Willow Cafe Launch", "Willow Cafe", "$9,500", "$6,100", 64, "Needs Review", "Production"),
    ("Atlas Packaging", "Atlas Foods", "$7,000", "$6,700", 94, "Invoice Pending", "Final QA"),
    ("Northline Interiors Site", "Northline Interiors", "$11,200", "$4,600", 41, "On Track", "Wireframing"),
    ("Paper & Pine Seasonal Promo", "Paper & Pine", "$6,300", "$2,700", 38, "On Track", "Strategy"),
    ("Aurora Bakery Visual Refresh", "Aurora Bakery", "$8,800", "$5,200", 59, "Needs Review", "Brand Updates"),
    ("Monarch Fitness Campaign", "Monarch Fitness", "$13,500", "$10,900", 81, "Invoice Pending", "Launch Prep"),
    ("Cedar Dental Social Pack", "Cedar Dental", "$5,700", "$1,900", 29, "On Track", "Concept"),
]

SEED_CLIENTS = [
    ("Blue Peak", "maya@bluepeak.com", "$1,200"),
    ("Willow Cafe", "owner@willowcafe.com", "$2,450"),
    ("Atlas Foods", "ops@atlasfoods.com", "$3,100"),
    ("Golden Hour Studio", "sam@goldenhour.com", "$2,200"),
    ("Northline Interiors", "nina@northline.com", "$1,600"),
    ("Paper & Pine", "hello@paperandpine.com", "$0"),
    ("Aurora Bakery", "ops@aurorabakery.com", "$1,050"),
    ("Monarch Fitness", "team@monarchfit.com", "$4,250"),
    ("Cedar Dental", "frontdesk@cedardental.com", "$850"),
]

# invoice_id, client, status, amount, paid_amount, sent_date (ISO or NULL), days_overdue (0 if not overdue)
SEED_INVOICES = [
    ("INV-2391", "Blue Peak", "Paid", "$4,000", "$4,000", "2026-01-05", 0),
    ("INV-2392", "Willow Cafe", "Partial", "$2,450", "$1,100", "2026-01-12", 0),
    ("INV-2393", "Atlas Foods", "Overdue", "$3,100", "$0", "2025-12-20", 12),
    ("INV-2394", "Golden Hour Studio", "Draft", "$1,800", "$0", None, 0),
    ("INV-2395", "Northline Interiors", "Partial", "$1,600", "$800", "2026-01-08", 0),
    ("INV-2396", "Aurora Bakery", "Paid", "$2,200", "$2,200", "2026-01-02", 0),
    ("INV-2397", "Monarch Fitness", "Partial", "$4,250", "$1,500", "2025-12-15", 18),
    ("INV-2398", "Cedar Dental", "Draft", "$850", "$0", None, 0),
    ("INV-2399", "Paper & Pine", "Paid", "$1,400", "$1,400", "2025-12-28", 0),
    ("INV-2400", "Maple Home", "Partial", "$2,900", "$1,200", "2026-01-10", 0),
    ("INV-2401", "Riverstone Cafe", "Partial", "$1,750", "$500", "2026-01-14", 0),
    ("INV-2402", "Summit Co", "Overdue", "$2,400", "$0", "2025-12-10", 22),
]

SEED_WORKFLOW_EVENTS = [
    (
        "trigger",
        "Invoice INV-2392 sent → follow-up task created for "
        + (date.today() + timedelta(days=5)).isoformat(),
    ),
    (
        "trigger",
        "Payment received INV-2391 → team notified; Blue Peak Rebrand phase unlocked: Production",
    ),
    (
        "info",
        "Automation: Invoice Sent → schedule client follow-up in 5 business days",
    ),
    (
        "info",
        "Automation: Payment Received → Slack #billing + advance project phase when gates pass",
    ),
]

SEED_TASKS = [
    ("Finalize Blue Peak logo lockups", "Blue Peak Rebrand", "High"),
    ("Approve Willow social ad set", "Willow Cafe Launch", "Medium"),
    ("Send Atlas invoice follow-up", "Atlas Packaging", "High"),
    ("Update moodboard for Golden Hour", "Retainer", "Low"),
    ("Create sitemap draft", "Northline Interiors Site", "Medium"),
    ("Review ad copy set", "Paper & Pine Seasonal Promo", "Low"),
    ("Prep launch checklist", "Monarch Fitness Campaign", "High"),
    ("Finalize icon set", "Aurora Bakery Visual Refresh", "Medium"),
    ("QA responsive layouts", "Cedar Dental Social Pack", "Low"),
    ("Submit weekly client summary", "Operations", "High"),
    ("Sync billing notes with finance", "Operations", "Medium"),
]

SEED_TIME_ENTRIES = [
    ("Payal", "Blue Peak Rebrand", "6.5h", "Mon"),
    ("Ari", "Willow Cafe Launch", "4.0h", "Tue"),
    ("Payal", "Atlas Packaging", "5.5h", "Wed"),
    ("Maya", "Northline Interiors Site", "3.5h", "Thu"),
    ("Ari", "Aurora Bakery Visual Refresh", "4.2h", "Thu"),
    ("Payal", "Monarch Fitness Campaign", "5.8h", "Fri"),
    ("Nikhil", "Cedar Dental Social Pack", "3.0h", "Fri"),
    ("Maya", "Paper & Pine Seasonal Promo", "2.8h", "Mon"),
]

NORTH_SEED_PROJECTS = [
    ("Signal Labs Platform Sprint", "Signal Labs", "$24,000", "$21,800", 91, "Invoice Pending", "Launch"),
    ("Harbor Apps Mobile Relaunch", "Harbor Apps", "$18,000", "$7,200", 40, "Needs Review", "Build"),
    ("Figment AI Brand System", "Figment AI", "$32,000", "$19,500", 61, "On Track", "Design"),
    ("Beacon Health Portal UX", "Beacon Health", "$14,500", "$8,900", 52, "Needs Review", "Discovery"),
    ("Copperfield Coffee Rebrand", "Copperfield Coffee", "$9,200", "$2,100", 22, "On Track", "Strategy"),
]

NORTH_SEED_CLIENTS = [
    ("Signal Labs", "billing@signallabs.io", "$8,200"),
    ("Harbor Apps", "ops@harborapps.com", "$11,400"),
    ("Figment AI", "finance@figment.ai", "$3,900"),
    ("Beacon Health", "vendor@beaconhealth.org", "$2,850"),
    ("Copperfield Coffee", "hello@copperfield.coffee", "$0"),
]

NORTH_SEED_INVOICES = [
    ("NLC-104", "Signal Labs", "Overdue", "$12,000", "$3,000", "2025-12-01", 28),
    ("NLC-105", "Harbor Apps", "Overdue", "$11,400", "$0", "2025-12-18", 22),
    ("NLC-106", "Figment AI", "Partial", "$19,500", "$12,000", "2026-01-05", 0),
    ("NLC-107", "Beacon Health", "Partial", "$4,000", "$1,000", "2026-01-12", 0),
    ("NLC-108", "Copperfield Coffee", "Sent", "$2,100", "$0", "2026-01-20", 0),
    ("NLC-109", "Signal Labs", "Paid", "$5,000", "$5,000", "2025-11-15", 0),
]

NORTH_SEED_WORKFLOW_EVENTS = [
    (
        "trigger",
        "Invoice NLC-105 sent → principal follow-up scheduled for "
        + (date.today() + timedelta(days=2)).isoformat(),
    ),
    ("trigger", "Overdue NLC-104 → finance thread + pause launch scope until payment plan"),
    ("info", "North Loop policy: stricter health JSON flags AR earlier than balanced profile"),
    ("info", "Automation: partial balance → weekly AR stand-up item"),
]

NORTH_SEED_TASKS = [
    ("Collect payment plan for NLC-104", "Signal Labs Platform Sprint", "High"),
    ("Unblock Harbor App Store assets", "Harbor Apps Mobile Relaunch", "High"),
    ("Figment brand approvals round 2", "Figment AI Brand System", "Medium"),
    ("Beacon stakeholder workshop deck", "Beacon Health Portal UX", "Medium"),
    ("Copperfield packaging proofs", "Copperfield Coffee Rebrand", "Low"),
    ("Prep board slide on AR aging", "Operations", "High"),
]

NORTH_SEED_TIME_ENTRIES = [
    ("Jordan", "Signal Labs Platform Sprint", "7.0h", "Mon"),
    ("Sam", "Harbor Apps Mobile Relaunch", "5.5h", "Tue"),
    ("Jordan", "Figment AI Brand System", "6.0h", "Wed"),
    ("Riley", "Beacon Health Portal UX", "4.0h", "Thu"),
    ("Sam", "Copperfield Coffee Rebrand", "3.0h", "Fri"),
]

AGENCY_SEEDS = {
    "balanced": {
        "projects": SEED_PROJECTS,
        "clients": SEED_CLIENTS,
        "invoices": SEED_INVOICES,
        "workflow_events": SEED_WORKFLOW_EVENTS,
        "tasks": SEED_TASKS,
        "time_entries": SEED_TIME_ENTRIES,
    },
    "strict": {
        "projects": NORTH_SEED_PROJECTS,
        "clients": NORTH_SEED_CLIENTS,
        "invoices": NORTH_SEED_INVOICES,
        "workflow_events": NORTH_SEED_WORKFLOW_EVENTS,
        "tasks": NORTH_SEED_TASKS,
        "time_entries": NORTH_SEED_TIME_ENTRIES,
    },
}


def get_current_agency_id():
    if not has_request_context():
        return DEFAULT_AGENCY
    aid = request.cookies.get(AGENCY_COOKIE, DEFAULT_AGENCY)
    if aid not in AGENCIES:
        return DEFAULT_AGENCY
    return aid


def get_db_path(agency_id=None):
    aid = agency_id or get_current_agency_id()
    return BASE_DIR / AGENCIES[aid]["db_filename"]


def get_db_connection():
    connection = sqlite3.connect(get_db_path())
    connection.row_factory = sqlite3.Row
    return connection


def load_health_config(agency_id: str) -> dict:
    path = CONFIG_DIR / AGENCIES[agency_id]["health_config"]
    if not path.is_file():
        path = CONFIG_DIR / AGENCIES[DEFAULT_AGENCY]["health_config"]
    with open(path, encoding="utf-8") as fp:
        data = json.load(fp)
    data.pop("_comment", None)
    return data


def initialize_db(agency_id: str):
    if agency_id not in AGENCIES:
        return
    seeds = AGENCY_SEEDS[agency_id]
    db_path = get_db_path(agency_id)
    with sqlite3.connect(db_path) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                client TEXT NOT NULL,
                budget TEXT NOT NULL,
                used TEXT NOT NULL,
                progress INTEGER NOT NULL,
                billing_status TEXT NOT NULL,
                phase TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                contact TEXT NOT NULL,
                outstanding TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_id TEXT NOT NULL,
                client TEXT NOT NULL,
                status TEXT NOT NULL,
                amount TEXT NOT NULL,
                paid_amount TEXT NOT NULL DEFAULT '$0',
                sent_date TEXT,
                days_overdue INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        # For old DBs created before partial-payment support.
        try:
            connection.execute(
                "ALTER TABLE invoices ADD COLUMN paid_amount TEXT NOT NULL DEFAULT '$0'"
            )
        except sqlite3.OperationalError:
            pass
        try:
            connection.execute("ALTER TABLE invoices ADD COLUMN sent_date TEXT")
        except sqlite3.OperationalError:
            pass
        try:
            connection.execute(
                "ALTER TABLE invoices ADD COLUMN days_overdue INTEGER NOT NULL DEFAULT 0"
            )
        except sqlite3.OperationalError:
            pass
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS workflow_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                summary TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task TEXT NOT NULL,
                project TEXT NOT NULL,
                priority TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS time_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                person TEXT NOT NULL,
                project TEXT NOT NULL,
                hours TEXT NOT NULL,
                day_label TEXT NOT NULL
            )
            """
        )

        refresh_seed_data(connection, seeds)
        connection.commit()


def refresh_seed_data(connection, seeds):
    sp = seeds["projects"]
    sc = seeds["clients"]
    si = seeds["invoices"]
    sw = seeds["workflow_events"]
    st = seeds["tasks"]
    ste = seeds["time_entries"]

    if connection.execute("SELECT COUNT(*) AS count FROM projects").fetchone()["count"] < len(sp):
        connection.execute("DELETE FROM projects")
        connection.executemany(
            """
            INSERT INTO projects
            (name, client, budget, used, progress, billing_status, phase)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            sp,
        )

    if connection.execute("SELECT COUNT(*) AS count FROM clients").fetchone()["count"] < len(sc):
        connection.execute("DELETE FROM clients")
        connection.executemany(
            "INSERT INTO clients (name, contact, outstanding) VALUES (?, ?, ?)",
            sc,
        )

    invoice_count = connection.execute("SELECT COUNT(*) AS count FROM invoices").fetchone()["count"]
    partial_count = connection.execute(
        "SELECT COUNT(*) AS count FROM invoices WHERE status = 'Partial'"
    ).fetchone()["count"]
    overdue_with_days = connection.execute(
        "SELECT COUNT(*) AS count FROM invoices WHERE status = 'Overdue' AND days_overdue > 7"
    ).fetchone()["count"]
    min_partials = 2 if len(si) < 8 else 3
    if invoice_count < len(si) or partial_count < min_partials or overdue_with_days < 1:
        connection.execute("DELETE FROM invoices")
        connection.executemany(
            """
            INSERT INTO invoices
            (invoice_id, client, status, amount, paid_amount, sent_date, days_overdue)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            si,
        )

    if connection.execute("SELECT COUNT(*) AS count FROM workflow_events").fetchone()["count"] == 0:
        connection.executemany(
            "INSERT INTO workflow_events (event_type, summary) VALUES (?, ?)",
            sw,
        )

    if connection.execute("SELECT COUNT(*) AS count FROM tasks").fetchone()["count"] < len(st):
        connection.execute("DELETE FROM tasks")
        connection.executemany(
            "INSERT INTO tasks (task, project, priority) VALUES (?, ?, ?)",
            st,
        )

    if connection.execute("SELECT COUNT(*) AS count FROM time_entries").fetchone()["count"] < len(ste):
        connection.execute("DELETE FROM time_entries")
        connection.executemany(
            "INSERT INTO time_entries (person, project, hours, day_label) VALUES (?, ?, ?, ?)",
            ste,
        )


def load_dashboard_data():
    with get_db_connection() as connection:
        projects = [dict(row) for row in connection.execute("SELECT * FROM projects ORDER BY id").fetchall()]
        clients = [dict(row) for row in connection.execute("SELECT * FROM clients ORDER BY id").fetchall()]
        invoices = []
        for row in connection.execute("SELECT * FROM invoices ORDER BY id").fetchall():
            balance = max(parse_money(row["amount"]) - parse_money(row["paid_amount"]), 0)
            invoices.append(
                {
                    "id": row["invoice_id"],
                    "client": row["client"],
                    "status": row["status"],
                    "amount": row["amount"],
                    "paid_amount": row["paid_amount"],
                    "balance_due": f"${balance:,.0f}",
                    "balance_value": balance,
                    "sent_date": row["sent_date"] if "sent_date" in row.keys() else None,
                    "days_overdue": int(row["days_overdue"] or 0)
                    if "days_overdue" in row.keys()
                    else 0,
                }
            )
        workflow_events = [
            dict(row)
            for row in connection.execute(
                "SELECT event_type, summary, created_at FROM workflow_events ORDER BY id DESC LIMIT 12"
            ).fetchall()
        ]
        tasks = [dict(row) for row in connection.execute("SELECT * FROM tasks ORDER BY id").fetchall()]
        time_entries = [
            {
                "person": row["person"],
                "project": row["project"],
                "hours": row["hours"],
                "date": row["day_label"],
            }
            for row in connection.execute("SELECT * FROM time_entries ORDER BY id").fetchall()
        ]

    outstanding_total = sum(
        parse_money(item["balance_due"]) for item in invoices if item["status"] in {"Overdue", "Sent", "Partial"}
    )
    agency_id = get_current_agency_id()
    meta = AGENCIES[agency_id]
    health_config = load_health_config(agency_id)

    kpis = {
        "monthly_revenue": meta["monthly_revenue_display"],
        "outstanding_invoices": f"${outstanding_total:,.0f}",
        "active_projects": len(projects),
    }
    ai_insights = build_ai_insights(projects, invoices, tasks)
    client_health = build_client_health_scores(clients, invoices, projects, health_config)
    return {
        "kpis": kpis,
        "projects": projects,
        "clients": clients,
        "invoices": invoices,
        "tasks": tasks,
        "time_entries": time_entries,
        "workflow_events": workflow_events,
        "ai_insights": ai_insights,
        "client_health": client_health,
        "agency_id": agency_id,
        "health_config_file": meta["health_config"],
    }


def parse_money(value):
    return float(value.replace("$", "").replace(",", "").strip())


def _budget_used_ratio(project):
    try:
        return parse_money(project["used"]) / max(parse_money(project["budget"]), 1)
    except (ValueError, ZeroDivisionError, KeyError):
        return 0.0


def _suggested_client_action(tier, reasons):
    rset = set(reasons)
    if tier == "critical":
        if "Scope exceeded" in rset or "Project delayed" in rset:
            return "Request deposit before next phase and document revised scope in writing."
        if "Pays late" in rset:
            return "Require payment on overdue or partial balances before scheduling further work."
        return "Escalate with principal: align on cash + delivery before continuing burn."
    if tier == "at_risk":
        return "Schedule a short check-in: confirm payment timing and lock the next milestone date."
    return "Maintain cadence; optional quarterly relationship review."


def build_client_health_scores(clients, invoices, projects, health_config):
    """
    Strategic client health: Healthy / At Risk / Critical from invoices + projects + AR.
    Thresholds come from config/health_*.json per demo profile.
    """
    tier_rank = {"critical": 0, "at_risk": 1, "healthy": 2}
    cfg = health_config
    billing_scope_high = frozenset(cfg["billing_scope_high_statuses"])
    needs_review = cfg["billing_needs_review"]
    late_billing = cfg["late_stage_billing"]
    rows = []

    for client in clients:
        name = client["name"]
        client_invoices = [inv for inv in invoices if inv["client"] == name]
        client_projects = [proj for proj in projects if proj["client"] == name]

        reasons = []
        score = 0

        overdue = [inv for inv in client_invoices if inv["status"] == "Overdue"]
        if overdue:
            reasons.append("Pays late")
            score += int(cfg["overdue_base_score"])
            worst_days = max((inv.get("days_overdue") or 0) for inv in overdue)
            if worst_days >= int(cfg["overdue_worst_days_high"]):
                score += int(cfg["overdue_worst_days_high_bonus"])
            elif worst_days >= int(cfg["overdue_worst_days_mid"]):
                score += int(cfg["overdue_worst_days_mid_bonus"])

        p_floor = float(cfg["partial_balance_floor"])
        partials = [
            inv
            for inv in client_invoices
            if inv["status"] == "Partial" and inv.get("balance_value", 0) >= p_floor
        ]
        if partials and "Pays late" not in reasons:
            reasons.append("Pays late")
            score += int(cfg["partial_pays_late_score"])
        elif partials:
            score += int(cfg["partial_when_already_late_score"])

        prog_delayed_lt = int(cfg["progress_delayed_lt"])
        prog_nr_lt = int(cfg["progress_needs_review_lt"])
        proj_delay_score = int(cfg["project_delayed_score"])
        br_high = float(cfg["budget_ratio_high"])
        br_mid = float(cfg["budget_ratio_mid"])
        scope_hi = int(cfg["scope_exceeded_score_high"])
        scope_mid = int(cfg["scope_exceeded_score_mid"])
        ls_prog = int(cfg["late_stage_progress_gte"])
        ls_score = int(cfg["late_stage_score"])

        for proj in client_projects:
            prog = int(proj.get("progress") or 0)
            billing = proj.get("billing_status") or ""
            ratio = _budget_used_ratio(proj)

            if prog < prog_delayed_lt or (prog < prog_nr_lt and billing == needs_review):
                if "Project delayed" not in reasons:
                    reasons.append("Project delayed")
                score += proj_delay_score

            if ratio >= br_high and billing in billing_scope_high:
                if "Scope exceeded" not in reasons:
                    reasons.append("Scope exceeded")
                score += scope_hi
            elif ratio >= br_mid and billing == needs_review:
                if "Scope exceeded" not in reasons:
                    reasons.append("Scope exceeded")
                score += scope_mid

            if billing == late_billing and prog >= ls_prog:
                reasons.append("Late-stage billing risk")
                score += ls_score

        outstanding = parse_money(client.get("outstanding") or "$0")
        oh = float(cfg["outstanding_high_gte"])
        om = float(cfg["outstanding_mid_gte"])
        ohs = int(cfg["outstanding_high_score"])
        oms = int(cfg["outstanding_mid_score"])
        if outstanding >= oh:
            reasons.append("High receivables exposure")
            score += ohs
        elif outstanding >= om and (overdue or partials):
            reasons.append("High receivables exposure")
            score += oms

        crit_score = int(cfg["tier_critical_min_score"])
        crit_ar = float(cfg["tier_critical_overdue_outstanding_gte"])
        at_risk_score = int(cfg["tier_at_risk_min_score"])

        if score >= crit_score or (overdue and outstanding >= crit_ar):
            tier = "critical"
        elif score >= at_risk_score:
            tier = "at_risk"
        else:
            tier = "healthy"

        if tier == "healthy" and not reasons:
            reasons = ["On track across billing and delivery signals"]

        rows.append(
            {
                "name": name,
                "tier": tier,
                "tier_label": {"healthy": "Healthy", "at_risk": "At Risk", "critical": "Critical"}[tier],
                "reasons": reasons[:5],
                "suggested_action": _suggested_client_action(tier, reasons),
                "_score": score,
            }
        )

    rows.sort(key=lambda row: (tier_rank[row["tier"]], -row["_score"], row["name"]))
    for row in rows:
        row.pop("_score", None)
    return rows


def build_ai_insights(projects, invoices, tasks):
    overdue_total = sum(parse_money(item["amount"]) for item in invoices if item["status"] == "Overdue")
    sent_total = sum(parse_money(item["amount"]) for item in invoices if item["status"] == "Sent")
    high_priority_count = sum(1 for task in tasks if task["priority"] == "High")

    at_risk_projects = [
        item for item in projects if item["progress"] < 60 or item["billing_status"] == "Invoice Pending"
    ]
    at_risk_projects.sort(key=lambda item: item["progress"])
    top_at_risk = at_risk_projects[:3]

    action_items = []
    if overdue_total > 0:
        action_items.append(
            f"Follow up overdue invoices (${overdue_total:,.0f}) to reduce immediate cashflow risk."
        )
    if high_priority_count >= 3:
        action_items.append(
            f"{high_priority_count} high-priority tasks are open. Focus on these in the next sprint block."
        )
    if top_at_risk:
        action_items.append(
            f"Project delivery risk is elevated on {top_at_risk[0]['name']} ({top_at_risk[0]['progress']}% progress)."
        )

    followup_drafts = [
        {
            "label": "Overdue Invoice Reminder",
            "draft": (
                "Hi {client},\n\n"
                "Quick reminder that invoice {invoice_id} is currently overdue. "
                "Please share expected payment timing so we can keep delivery planning aligned.\n\n"
                "Thank you,\nOpsPilot"
            ),
        },
        {
            "label": "Project Delay Update",
            "draft": (
                "Hi {client},\n\n"
                "We want to flag a schedule risk on {project}. "
                "Current progress is {progress}% and we are prioritizing the final milestone tasks. "
                "We will send a revised timeline by end of day.\n\n"
                "Thanks,\nOpsPilot"
            ),
        },
        {
            "label": "Scope Change Confirmation",
            "draft": (
                "Hi {client},\n\n"
                "Confirming the latest scope change discussed today. "
                "We will include it in the next delivery batch and reflect any effort adjustments in the upcoming invoice.\n\n"
                "Best,\nOpsPilot"
            ),
        },
    ]

    return {
        "cashflow_risk_score": min(100, int((overdue_total / 12000) * 100)),
        "delivery_risk_score": min(100, int((len(top_at_risk) * 25) + (high_priority_count * 4))),
        "overdue_total": f"${overdue_total:,.0f}",
        "sent_total": f"${sent_total:,.0f}",
        "top_at_risk_projects": top_at_risk,
        "action_items": action_items,
        "followup_drafts": followup_drafts,
    }


PROMPT_IDS = {
    "focus_today": "What should I focus on today?",
    "clients_at_risk": "Which clients are at risk this week?",
    "blockers": "Summarize all blockers",
    "weekly_update": "Draft a weekly client update across all projects",
}


def assistant_focus_today(tasks, invoices, projects):
    lines = ["## Today's focus\n"]
    high = [t for t in tasks if t["priority"] == "High"][:5]
    if high:
        lines.append("**High-priority tasks**")
        for t in high:
            lines.append(f"- {t['task']} ({t['project']})")
    overdue = [i for i in invoices if i["status"] == "Overdue"]
    if overdue:
        lines.append("\n**Overdue invoices (act first)**")
        for inv in overdue[:5]:
            lines.append(
                f"- {inv['id']} | {inv['client']} | balance {inv['balance_due']} | "
                f"{inv.get('days_overdue', 0)}d overdue"
            )
    risky = [p for p in projects if p["progress"] < 55 or p["billing_status"] == "Invoice Pending"]
    risky.sort(key=lambda p: p["progress"])
    if risky:
        lines.append("\n**Delivery risk**")
        for p in risky[:3]:
            lines.append(f"- {p['name']} — {p['progress']}% ({p['billing_status']})")
    if len(lines) == 1:
        lines.append("No urgent signals. Review tasks and upcoming milestones.")
    return "\n".join(lines)


def assistant_clients_at_risk(clients, invoices):
    lines = ["## Clients at risk this week\n"]
    overdue_by_client = {}
    for inv in invoices:
        if inv["status"] != "Overdue":
            continue
        overdue_by_client.setdefault(inv["client"], []).append(inv)
    for c in clients:
        name = c["name"]
        outs = parse_money(c["outstanding"])
        oinv = overdue_by_client.get(name, [])
        if outs >= 1500 or oinv:
            lines.append(f"**{name}** — outstanding {c['outstanding']}")
            if oinv:
                for inv in oinv:
                    lines.append(
                        f"  - {inv['id']}: {inv['balance_due']} overdue ({inv.get('days_overdue', 0)}d)"
                    )
    if len(lines) == 1:
        lines.append("No elevated client risk from current data.")
    return "\n".join(lines)


def assistant_blockers(tasks, projects, invoices):
    lines = ["## Blockers & friction\n"]
    review = [p for p in projects if p["billing_status"] in {"Needs Review", "Invoice Pending"}]
    if review:
        lines.append("**Projects needing attention**")
        for p in review:
            lines.append(f"- {p['name']} ({p['client']}): {p['billing_status']} @ {p['progress']}%")
    highs = [t for t in tasks if t["priority"] == "High"]
    if highs:
        lines.append("\n**Open high-priority tasks**")
        for t in highs[:8]:
            lines.append(f"- {t['task']} — {t['project']}")
    overdue = [i for i in invoices if i["status"] == "Overdue" and parse_money(i["balance_due"]) > 0]
    if overdue:
        lines.append("\n**Cash blockers (overdue balances)**")
        for inv in overdue:
            lines.append(f"- {inv['id']} {inv['client']}: {inv['balance_due']}")
    if len(lines) == 1:
        lines.append("No major blockers flagged.")
    return "\n".join(lines)


def assistant_weekly_update(projects):
    lines = [
        "## Weekly client update (draft)\n",
        "Hi everyone,\n",
        "Quick studio update across active work:",
    ]
    for p in projects:
        lines.append(
            f"- **{p['name']}** ({p['client']}): {p['phase']} phase, "
            f"{p['progress']}% complete, billing {p['billing_status']}."
        )
    lines.append(
        "\nNext week we will prioritize final QA on anything in late production and confirm invoice timing "
        "on pending milestones.\n\nThanks,\nOpsPilot"
    )
    return "\n".join(lines)


def parse_invoice_nl_query(message: str, invoices):
    """Match natural language like: invoices > $2k overdue more than 7 days."""
    ml = message.lower()
    if "invoice" not in ml:
        return None

    min_balance = None
    amt_match = re.search(r">\s*\$?\s*([\d,]+)\s*(k)?", message, re.I)
    if amt_match:
        num = float(amt_match.group(1).replace(",", ""))
        if amt_match.group(2) and amt_match.group(2).lower() == "k":
            num *= 1000
        min_balance = num

    min_days = None
    days_match = re.search(
        r"more than\s+(\d+)\s+days?|greater than\s+(\d+)\s+days?|(\d+)\+\s*days",
        ml,
    )
    if days_match:
        min_days = int(next(g for g in days_match.groups() if g is not None))

    wants_overdue = "overdue" in ml
    if min_balance is None and min_days is None and not wants_overdue:
        return None

    out = []
    for inv in invoices:
        bal = inv.get("balance_value", parse_money(inv["balance_due"]))
        days = int(inv.get("days_overdue", 0) or 0)
        if wants_overdue and inv["status"] != "Overdue":
            continue
        if min_balance is not None and bal <= min_balance:
            continue
        if min_days is not None and days <= min_days:
            continue
        out.append(inv)
    return out


def run_assistant(message: str, data: dict) -> str:
    ml = message.strip().lower()
    if not ml:
        return "Ask a question or pick a quick prompt."

    if "focus" in ml and "today" in ml:
        return assistant_focus_today(data["tasks"], data["invoices"], data["projects"])
    if ("client" in ml and "risk" in ml) or "at risk" in ml:
        return assistant_clients_at_risk(data["clients"], data["invoices"])
    if "blocker" in ml:
        return assistant_blockers(data["tasks"], data["projects"], data["invoices"])
    if "weekly" in ml and ("update" in ml or "draft" in ml):
        return assistant_weekly_update(data["projects"])

    nl = parse_invoice_nl_query(message, data["invoices"])
    if nl is not None:
        if not nl:
            return "No invoices matched that query. Try: overdue balance > $2,000 and more than 7 days overdue."
        lines = ["## Matching invoices\n"]
        for inv in nl:
            lines.append(
                f"- **{inv['id']}** | {inv['client']} | balance **{inv['balance_due']}** | "
                f"{inv['status']} | {inv.get('days_overdue', 0)}d overdue"
            )
        return "\n".join(lines)

    return (
        "Try a **quick prompt** above, or ask in plain language, for example:\n"
        "`Show me invoices > $2K overdue more than 7 days`"
    )


@app.post("/api/assistant")
def api_assistant():
    body = request.get_json(silent=True) or {}
    prompt_id = body.get("prompt_id")
    message = (body.get("message") or "").strip()
    if prompt_id and prompt_id in PROMPT_IDS:
        message = PROMPT_IDS[prompt_id]
    if not message:
        return jsonify({"error": "message or prompt_id required"}), 400
    data = load_dashboard_data()
    answer = run_assistant(message, data)
    return jsonify({"answer": answer})


@app.post("/api/agency")
def api_agency():
    body = request.get_json(silent=True) or {}
    aid = (body.get("agency_id") or DEFAULT_AGENCY).strip()
    if aid not in AGENCIES:
        return jsonify({"error": "Unknown profile."}), 400
    response = jsonify({"ok": True, "agency_id": aid, "label": AGENCIES[aid]["label"]})
    response.set_cookie(AGENCY_COOKIE, aid, max_age=60 * 60 * 24 * 90, samesite="Lax", path="/")
    return response


@app.get("/")
def home():
    agency_options = [{"id": aid, "label": AGENCIES[aid]["label"]} for aid in AGENCIES]
    aid = get_current_agency_id()
    meta = AGENCIES[aid]
    return render_template(
        "index.html",
        data=load_dashboard_data(),
        agency_options=agency_options,
        current_agency_label=meta["label"],
        browser_title_suffix=meta["browser_title"],
    )


# Run on import so production servers (e.g. Gunicorn) seed/migrate SQLite without `if __name__` block.
for _agency_id in AGENCIES:
    initialize_db(_agency_id)

if __name__ == "__main__":
    app.run(debug=True)