#!/usr/bin/env python3
"""SQLite storage for the Employee Security Training Platform.

Tables:
  employees      — demo staff (name, email, department)
  quiz_attempts  — one row per quiz taken (employee, lesson, score/5, %)
  phishing_sims  — one row per simulated phishing exercise (template,
                   employee, clicked or not, timestamps)

The database file is created next to this module (training.db) and is
ignored by git (.gitignore). Demo data is seeded by seed_demo().
"""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent / "training.db"

DEMO_EMPLOYEES = [
    ("Yasmine El Fassi", "yasmine.demo@example.ma", "Ventes"),
    ("Omar Benali", "omar.demo@example.ma", "Ventes"),
    ("Sara Idrissi", "sara.demo@example.ma", "Comptabilité"),
    ("Karim Haddad", "karim.demo@example.ma", "Comptabilité"),
    ("Nadia Toumi", "nadia.demo@example.ma", "Informatique"),
    ("Mehdi Alaoui", "mehdi.demo@example.ma", "Informatique"),
    ("Lina Mansouri", "lina.demo@example.ma", "Informatique"),
    ("Adam Chraibi", "adam.demo@example.ma", "Ventes"),
]


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def connect(db_path=None):
    path = str(db_path or DB_PATH)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path=None):
    conn = connect(db_path)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            department TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS quiz_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL REFERENCES employees(id),
            lesson_id TEXT NOT NULL,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            percent INTEGER NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS phishing_sims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            template_id TEXT NOT NULL,
            employee_id INTEGER NOT NULL REFERENCES employees(id),
            clicked INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            clicked_at TEXT
        );
    """)
    conn.commit()
    return conn


def add_employee(name, email, department, db_path=None):
    conn = init_db(db_path)
    cur = conn.execute(
        "INSERT INTO employees (name, email, department, created_at) "
        "VALUES (?, ?, ?, ?)", (name, email, department, _now()))
    conn.commit()
    emp_id = cur.lastrowid
    conn.close()
    return emp_id


def list_employees(db_path=None):
    conn = init_db(db_path)
    rows = conn.execute("SELECT * FROM employees ORDER BY department, name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_employee(employee_id, db_path=None):
    conn = init_db(db_path)
    row = conn.execute("SELECT * FROM employees WHERE id = ?",
                       (employee_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def record_quiz_attempt(employee_id, lesson_id, score, total, percent,
                        db_path=None):
    conn = init_db(db_path)
    cur = conn.execute(
        "INSERT INTO quiz_attempts (employee_id, lesson_id, score, total, "
        "percent, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (employee_id, lesson_id, score, total, percent, _now()))
    conn.commit()
    attempt_id = cur.lastrowid
    conn.close()
    return attempt_id


def list_quiz_attempts(employee_id=None, db_path=None):
    conn = init_db(db_path)
    if employee_id:
        rows = conn.execute(
            "SELECT * FROM quiz_attempts WHERE employee_id = ? "
            "ORDER BY created_at DESC", (employee_id,)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM quiz_attempts ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def employee_scores(db_path=None):
    """Per-employee summary: quizzes taken, average %, best lesson scores."""
    conn = init_db(db_path)
    rows = conn.execute("""
        SELECT e.id, e.name, e.email, e.department,
               COUNT(q.id) AS quizzes_taken,
               COALESCE(ROUND(AVG(q.percent)), 0) AS avg_percent,
               COALESCE(MAX(q.percent), 0) AS best_percent
        FROM employees e
        LEFT JOIN quiz_attempts q ON q.employee_id = e.id
        GROUP BY e.id ORDER BY e.department, e.name
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def department_scores(db_path=None):
    """Per-department summary: employees, quizzes taken, average %."""
    conn = init_db(db_path)
    rows = conn.execute("""
        SELECT e.department,
               COUNT(DISTINCT e.id) AS employees,
               COUNT(q.id) AS quizzes_taken,
               COALESCE(ROUND(AVG(q.percent)), 0) AS avg_percent
        FROM employees e
        LEFT JOIN quiz_attempts q ON q.employee_id = e.id
        GROUP BY e.department ORDER BY e.department
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def create_phishing_sim(template_id, employee_id, db_path=None):
    conn = init_db(db_path)
    cur = conn.execute(
        "INSERT INTO phishing_sims (template_id, employee_id, clicked, "
        "created_at) VALUES (?, ?, 0, ?)", (template_id, employee_id, _now()))
    conn.commit()
    sim_id = cur.lastrowid
    conn.close()
    return sim_id


def list_phishing_sims(db_path=None):
    conn = init_db(db_path)
    rows = conn.execute("""
        SELECT s.*, e.name AS employee_name, e.department
        FROM phishing_sims s
        JOIN employees e ON e.id = s.employee_id
        ORDER BY s.created_at DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_phishing_sim(sim_id, db_path=None):
    conn = init_db(db_path)
    row = conn.execute("SELECT * FROM phishing_sims WHERE id = ?",
                       (sim_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def record_phishing_click(sim_id, db_path=None):
    """Record a click on a simulated phishing link (local demo only)."""
    conn = init_db(db_path)
    row = conn.execute("SELECT clicked FROM phishing_sims WHERE id = ?",
                       (sim_id,)).fetchone()
    if not row:
        conn.close()
        return False
    if not row["clicked"]:
        conn.execute("UPDATE phishing_sims SET clicked = 1, clicked_at = ? "
                     "WHERE id = ?", (_now(), sim_id))
        conn.commit()
    conn.close()
    return True


def phishing_stats(db_path=None):
    """Click rate per template and overall."""
    conn = init_db(db_path)
    rows = conn.execute("""
        SELECT template_id, COUNT(*) AS sent, SUM(clicked) AS clicked
        FROM phishing_sims GROUP BY template_id ORDER BY template_id
    """).fetchall()
    total = conn.execute(
        "SELECT COUNT(*) AS sent, COALESCE(SUM(clicked), 0) AS clicked "
        "FROM phishing_sims").fetchone()
    conn.close()
    per_template = [dict(r) for r in rows]
    overall = {"sent": total["sent"], "clicked": total["clicked"],
               "click_rate": round(100 * total["clicked"] / total["sent"])
               if total["sent"] else 0}
    return per_template, overall


def seed_demo(db_path=None):
    """Seed demo employees + a few demo quiz attempts and phishing sims.

    Idempotent: does nothing if employees already exist.
    All demo data is clearly labelled demo (example.ma addresses).
    """
    conn = init_db(db_path)
    count = conn.execute("SELECT COUNT(*) AS n FROM employees").fetchone()["n"]
    conn.close()
    if count:
        return False
    for name, email, dept in DEMO_EMPLOYEES:
        add_employee(name, email, dept, db_path=db_path)
    # Demo quiz attempts: a few employees have taken some lessons.
    demo_attempts = [
        (5, "phishing", 5, 5, 100), (5, "passwords", 4, 5, 80),
        (6, "phishing", 3, 5, 60), (6, "passwords", 4, 5, 80),
        (7, "phishing", 5, 5, 100), (7, "usb", 5, 5, 100),
        (1, "phishing", 4, 5, 80), (2, "phishing", 2, 5, 40),
        (3, "passwords", 5, 5, 100), (4, "wifi", 3, 5, 60),
    ]
    for emp, lesson, score, total, pct in demo_attempts:
        record_quiz_attempt(emp, lesson, score, total, pct, db_path=db_path)
    # Demo phishing sims: 4 sent, 1 clicked.
    for template_id, emp in [("fake-invoice", 1), ("password-reset", 2),
                             ("delivery-notice", 5), ("boss-request", 6)]:
        create_phishing_sim(template_id, emp, db_path=db_path)
    record_phishing_click(2, db_path=db_path)  # Omar clicked the reset email
    return True
