#!/usr/bin/env python3
"""Employee Security Training Platform v1 — command-line interface.

Defensive / legal only. Simulated phishing is training for your own staff,
with written permission, and this tool never sends email — it only generates
the simulated content and tracks clicks in a local demo.
"""
import argparse
import sys
from pathlib import Path

import db as dbmod
from phishing import get_template, list_templates
from trainer import LESSON_ORDER, get_lesson, grade_quiz, load_lessons, load_quiz


def cmd_list_lessons(_args):
    for les in load_lessons():
        print(f"{les.id:12} {les.title_en} / {les.title_fr} "
              f"({les.duration_min} min)")


def cmd_show_lesson(args):
    les = get_lesson(args.lesson)
    print(f"# {les.title_en}\n")
    print(les.body_en)
    print(f"\n---\n# {les.title_fr}\n")
    print(les.body_fr)


def cmd_quiz(args):
    """Interactive quiz in the terminal (no web UI needed)."""
    les = get_lesson(args.lesson)
    questions = load_quiz(args.lesson)
    print(f"Quiz: {les.title_en} — 5 questions. Answer 1-4.\n")
    answers = {}
    for i, q in enumerate(questions):
        print(f"{i + 1}. {q.question_en}")
        for j, opt in enumerate(q.options_en):
            print(f"   {j + 1}. {opt}")
        while True:
            choice = input("Your answer (1-4): ").strip()
            if choice in ("1", "2", "3", "4"):
                answers[i] = int(choice) - 1
                break
            print("Please enter 1, 2, 3 or 4.")
        print()
    result = grade_quiz(args.lesson, answers)
    print(f"Score: {result.score}/{result.total} ({result.percent}%) — "
          f"{'PASS' if result.passed() else 'FAIL (pass mark: 60%)'}")
    for i, q in enumerate(questions):
        d = result.details[i]
        mark = "OK" if d["correct"] else "X"
        print(f"  [{mark}] Q{i + 1}: {q.explanation_en}")
    if args.employee:
        dbmod.record_quiz_attempt(args.employee, args.lesson, result.score,
                                  result.total, result.percent)
        print(f"Recorded for employee #{args.employee}.")


def cmd_employees(_args):
    for e in dbmod.list_employees():
        print(f"#{e['id']:2} {e['name']:20} {e['email']:30} {e['department']}")


def cmd_add_employee(args):
    emp_id = dbmod.add_employee(args.name, args.email, args.department)
    print(f"Employee #{emp_id} added: {args.name} ({args.department})")


def cmd_dashboard(_args):
    print("== Departments ==")
    for d in dbmod.department_scores():
        print(f"{d['department']:15} {d['employees']} employee(s), "
              f"{d['quizzes_taken']} quiz(zes), avg {d['avg_percent']}%")
    print("\n== Employees ==")
    for e in dbmod.employee_scores():
        print(f"{e['name']:20} {e['department']:15} "
              f"{e['quizzes_taken']} quiz(zes), avg {e['avg_percent']}%, "
              f"best {e['best_percent']}%")


def cmd_phishing_list(_args):
    for t in list_templates():
        print(f"{t.id:16} [{t.difficulty:6}] {t.name_en} / {t.name_fr}")


def cmd_phishing_simulate(args):
    template = get_template(args.template)
    employee = dbmod.get_employee(args.employee)
    if not employee:
        print(f"Unknown employee #{args.employee}.", file=sys.stderr)
        sys.exit(1)
    sim_id = dbmod.create_phishing_sim(args.template, args.employee)
    print("TRAINING SIMULATION — local demo only, NO email was sent.")
    print(f"Simulation #{sim_id} — template '{template.id}' for "
          f"{employee['name']}.")
    print(f"\nSubject: {template.subject(args.lang)}")
    print(f"\n{template.body(args.lang, employee_name=employee['name'], company='Demo Company', sim_id=sim_id)}")
    print(f"\nDemo click link: http://127.0.0.1:3131/sim/click/{sim_id}")


def cmd_phishing_stats(_args):
    per_template, overall = dbmod.phishing_stats()
    print(f"Simulations sent: {overall['sent']}, clicks: "
          f"{overall['clicked']} ({overall['click_rate']}% click rate)")
    for t in per_template:
        rate = round(100 * t["clicked"] / t["sent"]) if t["sent"] else 0
        print(f"  {t['template_id']:16} {t['sent']} sent, {t['clicked']} "
              f"clicked ({rate}%)")


def cmd_report(args):
    from app import render_report_markdown
    md = render_report_markdown()
    if args.output:
        Path(args.output).write_text(md, encoding="utf-8")
        print(f"Report written to {args.output}")
    else:
        print(md)


def cmd_seed_demo(_args):
    if dbmod.seed_demo():
        print("Demo data seeded: 8 employees, 10 quiz attempts, "
              "4 phishing simulations.")
    else:
        print("Demo data already present — nothing to do.")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Employee Security Training Platform v1 — training only. "
                    "Simulated phishing is for your own staff, with written "
                    "permission. This tool never sends email.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("list-lessons", help="List the bundled lessons")
    p.set_defaults(func=cmd_list_lessons)

    p = sub.add_parser("show-lesson", help="Show a lesson (EN + FR)")
    p.add_argument("lesson", choices=LESSON_ORDER)
    p.set_defaults(func=cmd_show_lesson)

    p = sub.add_parser("quiz", help="Take a quiz in the terminal")
    p.add_argument("lesson", choices=LESSON_ORDER)
    p.add_argument("--employee", type=int, default=None,
                   help="Employee id to record the score for")
    p.set_defaults(func=cmd_quiz)

    p = sub.add_parser("employees", help="List employees")
    p.set_defaults(func=cmd_employees)

    p = sub.add_parser("add-employee", help="Add an employee")
    p.add_argument("name")
    p.add_argument("email")
    p.add_argument("department")
    p.set_defaults(func=cmd_add_employee)

    p = sub.add_parser("dashboard", help="Show per-employee and per-department scores")
    p.set_defaults(func=cmd_dashboard)

    p = sub.add_parser("phishing-list", help="List simulated phishing templates")
    p.set_defaults(func=cmd_phishing_list)

    p = sub.add_parser("phishing-simulate",
                       help="Generate a simulated phishing email (demo only, "
                            "no email is sent)")
    p.add_argument("--template", required=True,
                   choices=[t.id for t in list_templates()])
    p.add_argument("--employee", type=int, required=True)
    p.add_argument("--lang", choices=["en", "fr"], default="en")
    p.set_defaults(func=cmd_phishing_simulate)

    p = sub.add_parser("phishing-stats", help="Show simulated phishing click stats")
    p.set_defaults(func=cmd_phishing_stats)

    p = sub.add_parser("report", help="Markdown progress report")
    p.add_argument("--output", default=None)
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("seed-demo", help="Seed demo employees, attempts and sims")
    p.set_defaults(func=cmd_seed_demo)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
