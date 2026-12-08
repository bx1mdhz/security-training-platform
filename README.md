# Employee Security Training Platform v1

**Teach your staff to spot phishing, use strong passwords, and stay safe —
in French and English.**

A defensive Python training tool for small companies. It bundles 5 short
security lessons (phishing, passwords, USB, Wi-Fi, ransomware) in French and
English, a 5-question quiz per lesson with scoring, simulated phishing email
templates for training, and per-employee / per-department scores in SQLite.

> ⚠️ **Legal warning — read this first.**
> Simulated phishing is training for your **own staff only**, and only with
> **written permission** from the company. This tool only **generates** the
> simulated email content and tracks clicks in a **local demo** — it does
> **not send any email**. Every simulated email is clearly labelled
> **TRAINING SIMULATION** in the subject and at the top of the body, so
> nobody is deceived about the nature of the exercise. Never use this tool
> to phish, trick or test people outside your own company, and never send a
> simulated email to anyone without the company's written permission.

## What it includes

| Part | Details |
|---|---|
| 5 lessons | `lessons/*.md` — phishing, passwords, USB, Wi-Fi, ransomware; each in EN + FR |
| 5 quizzes | `lessons/*_quiz.json` — 5 questions per lesson, 4 options each, pass mark 60% |
| Simulated phishing | 4 templates (fake invoice, fake password reset, fake delivery, fake boss request), each labelled TRAINING SIMULATION, difficulty easy / medium / hard |
| Scores | SQLite: per-employee and per-department averages, quiz history, phishing click rate |
| Report | Markdown progress report (web download or CLI `--output report.md`) |
| Demo data | 8 demo employees (example.ma), 10 demo quiz attempts, 4 demo phishing sims — clearly labelled demo |

## Run it

```bash
cd security-training-platform
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
# Open http://127.0.0.1:3131
```

1. Click **Load demo data** (or run `python training_tool.py seed-demo`).
2. Open a lesson, read it, take its 5-question quiz.
3. Check the **Dashboard** for per-employee and per-department scores.
4. In **Phishing simulations**, generate a simulated email for a demo
   employee — the tool shows you the exact content (labelled TRAINING
   SIMULATION) and a local demo click link. **No email is ever sent.**
5. Download the **Report** as Markdown.

## CLI

```bash
python training_tool.py list-lessons
python training_tool.py show-lesson phishing
python training_tool.py quiz phishing --employee 5
python training_tool.py employees
python training_tool.py add-employee "Amina Berrada" amina@example.ma Ventes
python training_tool.py dashboard
python training_tool.py phishing-list
python training_tool.py phishing-simulate --template password-reset --employee 2 --lang fr
python training_tool.py phishing-stats
python training_tool.py report --output report.md
python training_tool.py seed-demo
```

## Files

| File | What it does |
|---|---|
| `app.py` | Flask web UI (lessons, quizzes, dashboard, phishing, report) — port 3131 |
| `training_tool.py` | Command-line interface |
| `trainer.py` | Lesson loading (Markdown EN/FR), quiz loading and grading |
| `phishing.py` | Simulated phishing templates, all labelled TRAINING SIMULATION |
| `db.py` | SQLite storage (`training.db`) + demo data |
| `lessons/` | Bundled lesson content (Markdown) and quizzes (JSON) |
| `templates/`, `static/` | Web UI |
| `tests/test_training.py` | Unit + web tests (pytest) |

## Test it

```bash
pip install pytest
pytest -q
```

## License

MIT — Mohamed Kadim, 2026. Defensive / training use only.

---

![Signature — KADIM Mohamed](static/signature.svg)

**BY: KADIM Mohamed**
