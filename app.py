#!/usr/bin/env python3
"""Employee Security Training Platform v1 — Flask web UI.

Defensive / legal only.
- Lessons and quizzes teach staff to spot phishing, use strong passwords,
  handle USB sticks, use Wi-Fi safely and survive ransomware.
- Simulated phishing is TRAINING ONLY: only for the user's own staff, only
  with written permission from the company. This tool only generates the
  simulated email content and tracks clicks in a local demo — it does NOT
  send any email. Every simulated email is labelled TRAINING SIMULATION.
- Demo data (employees, attempts, simulations) is clearly labelled demo
  and uses example.ma addresses.
"""
from flask import Flask, redirect, render_template, request, url_for

import db as dbmod
from phishing import get_template, list_templates
from trainer import LESSON_ORDER, get_lesson, grade_quiz, load_lessons, load_quiz

app = Flask(__name__)
app.secret_key = "security-training-local-only-change-me"


def _lang():
    return request.args.get("lang", "en") if request.method == "GET" \
        else request.form.get("lang", "en")


def render_report_markdown():
    """Markdown progress report: per-employee and per-department scores."""
    lines = ["# Employee Security Training — Progress Report", "",
             "Demo data: employees, scores and phishing simulations in this "
             "report are demo data (example.ma addresses).", ""]
    lines.append("## Per-department scores")
    lines.append("")
    lines.append("| Department | Employees | Quizzes taken | Average score |")
    lines.append("|---|---|---|---|")
    for d in dbmod.department_scores():
        lines.append(f"| {d['department']} | {d['employees']} | "
                     f"{d['quizzes_taken']} | {d['avg_percent']}% |")
    lines.append("")
    lines.append("## Per-employee scores")
    lines.append("")
    lines.append("| Employee | Department | Quizzes taken | Average score | Best score |")
    lines.append("|---|---|---|---|---|")
    for e in dbmod.employee_scores():
        lines.append(f"| {e['name']} | {e['department']} | "
                     f"{e['quizzes_taken']} | {e['avg_percent']}% | "
                     f"{e['best_percent']}% |")
    lines.append("")
    lines.append("## Simulated phishing (training only, local demo)")
    lines.append("")
    per_template, overall = dbmod.phishing_stats()
    lines.append(f"- Simulations sent: {overall['sent']}")
    lines.append(f"- Clicks: {overall['clicked']} "
                 f"({overall['click_rate']}% click rate)")
    for t in per_template:
        rate = round(100 * t["clicked"] / t["sent"]) if t["sent"] else 0
        lines.append(f"- {t['template_id']}: {t['sent']} sent, "
                     f"{t['clicked']} clicked ({rate}%)")
    return "\n".join(lines)


@app.route("/", methods=["GET"])
def index():
    lang = _lang()
    lessons = load_lessons()
    employees = dbmod.list_employees()
    return render_template("index.html", lessons=lessons, lang=lang,
                           employees=employees)


@app.route("/lesson/<lesson_id>", methods=["GET"])
def lesson(lesson_id):
    lang = _lang()
    try:
        les = get_lesson(lesson_id)
    except ValueError:
        return "Lesson not found.", 404
    employees = dbmod.list_employees()
    return render_template("lesson.html", lesson=les, lang=lang,
                           employees=employees)


@app.route("/quiz/<lesson_id>", methods=["GET", "POST"])
def quiz(lesson_id):
    lang = _lang()
    try:
        les = get_lesson(lesson_id)
        questions = load_quiz(lesson_id)
    except ValueError:
        return "Lesson or quiz not found.", 404
    employees = dbmod.list_employees()
    if request.method == "GET":
        return render_template("quiz.html", lesson=les, questions=questions,
                               lang=lang, employees=employees)
    employee_id = int(request.form.get("employee_id", 0))
    answers = {i: request.form.get(f"q{i}") for i in range(len(questions))}
    result = grade_quiz(lesson_id, answers)
    employee = dbmod.get_employee(employee_id)
    if employee:
        dbmod.record_quiz_attempt(employee_id, lesson_id, result.score,
                                  result.total, result.percent)
    return render_template("quiz_result.html", lesson=les,
                           questions=questions, result=result, lang=lang,
                           employee=employee)


@app.route("/dashboard", methods=["GET"])
def dashboard():
    employees = dbmod.employee_scores()
    departments = dbmod.department_scores()
    attempts = dbmod.list_quiz_attempts()
    per_template, overall = dbmod.phishing_stats()
    return render_template("dashboard.html", employees=employees,
                           departments=departments, attempts=attempts,
                           per_template=per_template, overall=overall)


@app.route("/phishing", methods=["GET", "POST"])
def phishing_page():
    message = None
    if request.method == "POST":
        template_id = request.form.get("template_id", "")
        employee_id = int(request.form.get("employee_id", 0))
        lang = request.form.get("lang", "en")
        try:
            template = get_template(template_id)
            employee = dbmod.get_employee(employee_id)
            if not employee:
                raise ValueError("Unknown employee.")
            sim_id = dbmod.create_phishing_sim(template_id, employee_id)
            subject = template.subject(lang)
            body = template.body(lang, employee_name=employee["name"],
                                 company="Demo Company", sim_id=sim_id)
            message = ("Simulation created (local demo only — No email was "
                       f"sent). Simulation #{sim_id}.")
            return render_template("phishing.html",
                                   templates=list_templates(),
                                   employees=dbmod.list_employees(),
                                   sims=dbmod.list_phishing_sims(),
                                   message=message, preview_subject=subject,
                                   preview_body=body, preview_template=template)
        except ValueError as exc:
            message = str(exc)
    return render_template("phishing.html", templates=list_templates(),
                           employees=dbmod.list_employees(),
                           sims=dbmod.list_phishing_sims(), message=message,
                           preview_subject=None, preview_body=None,
                           preview_template=None)


@app.route("/sim/click/<int:sim_id>", methods=["GET"])
def sim_click(sim_id):
    """Local demo click landing page: records the click, teaches the lesson.

    This URL only exists inside the local demo — no real email ever points
    here. In a real training, the trainer sends the simulated email (with
    permission) and this page is what a clicking employee sees.
    """
    sim = dbmod.get_phishing_sim(sim_id)
    if not sim:
        return "Simulation not found.", 404
    dbmod.record_phishing_click(sim_id)
    try:
        template = get_template(sim["template_id"])
        name = template.name_en
    except ValueError:
        name = sim["template_id"]
    employee = dbmod.get_employee(sim["employee_id"])
    return render_template("sim_click.html", sim=sim, template_name=name,
                           employee=employee)


@app.route("/report", methods=["GET"])
def report():
    fmt = request.args.get("format", "html")
    md = render_report_markdown()
    if fmt == "md":
        return md, 200, {
            "Content-Type": "text/markdown; charset=utf-8",
            "Content-Disposition": "attachment; filename=training-report.md",
        }
    return render_template("report.html", report_md=md)


@app.route("/seed-demo", methods=["POST"])
def seed_demo():
    seeded = dbmod.seed_demo()
    return redirect(url_for("index",
                            seeded="1" if seeded else "0"))


if __name__ == "__main__":
    dbmod.init_db()
    print("Employee Security Training Platform v1 — http://127.0.0.1:3131")
    print("Training only: simulated phishing is for your own staff, with "
          "written permission. This tool never sends email.")
    app.run(host="127.0.0.1", port=3131, debug=False)
