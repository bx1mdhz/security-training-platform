"""Tests for the Employee Security Training Platform v1.

Uses a temp SQLite database — no real data is touched. Web tests use the
Flask test client (no server, no network).
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

import db as dbmod  # noqa: E402
from phishing import get_template, list_templates  # noqa: E402
from trainer import (LESSON_ORDER, get_lesson, grade_quiz,  # noqa: E402
                     load_lessons, load_quiz)


@pytest.fixture
def tmpdb(tmp_path, monkeypatch):
    """Point the db module at a temp file for this test."""
    path = tmp_path / "test.db"
    monkeypatch.setattr(dbmod, "DB_PATH", path)
    dbmod.init_db()
    return path


# ---------------------------------------------------------------------------
# Lessons
# ---------------------------------------------------------------------------

def test_five_lessons_load():
    lessons = load_lessons()
    assert [l.id for l in lessons] == LESSON_ORDER
    assert len(lessons) == 5


def test_each_lesson_has_en_and_fr():
    for les in load_lessons():
        assert les.title_en and les.title_fr
        assert les.title_en != les.title_fr
        assert len(les.body_en) > 200, f"{les.id}: EN body too short"
        assert len(les.body_fr) > 200, f"{les.id}: FR body too short"
        assert les.duration_min > 0


def test_lesson_html_escapes_and_renders():
    les = get_lesson("phishing")
    html_out = les.body_html("en")
    assert "<p>" in html_out
    assert "phishing" in html_out.lower()
    assert "<script" not in html_out.lower()


def test_unknown_lesson_raises():
    with pytest.raises(ValueError):
        get_lesson("not-a-lesson")


# ---------------------------------------------------------------------------
# Quizzes
# ---------------------------------------------------------------------------

def test_each_quiz_has_five_questions_with_four_options():
    for lid in LESSON_ORDER:
        questions = load_quiz(lid)
        assert len(questions) == 5
        for q in questions:
            assert len(q.options_en) == 4
            assert len(q.options_fr) == 4
            assert 0 <= q.correct < 4
            assert q.question_en and q.question_fr
            assert q.explanation_en and q.explanation_fr


def test_grade_all_correct_is_100():
    questions = load_quiz("phishing")
    answers = {i: q.correct for i, q in enumerate(questions)}
    result = grade_quiz("phishing", answers)
    assert result.score == 5
    assert result.percent == 100
    assert result.passed()


def test_grade_all_wrong_is_0():
    questions = load_quiz("passwords")
    answers = {i: (q.correct + 1) % 4 for i, q in enumerate(questions)}
    result = grade_quiz("passwords", answers)
    assert result.score == 0
    assert result.percent == 0
    assert not result.passed()


def test_grade_partial_and_pass_mark():
    # 3/5 = 60% passes; 2/5 = 40% fails.
    questions = load_quiz("usb")
    answers = {i: q.correct if i < 3 else (q.correct + 1) % 4
               for i, q in enumerate(questions)}
    result = grade_quiz("usb", answers)
    assert result.score == 3 and result.percent == 60
    assert result.passed()
    answers = {i: q.correct if i < 2 else (q.correct + 1) % 4
               for i, q in enumerate(questions)}
    result = grade_quiz("usb", answers)
    assert result.score == 2 and result.percent == 40
    assert not result.passed()


def test_grade_missing_answers_count_as_wrong():
    result = grade_quiz("wifi", {})
    assert result.score == 0 and result.percent == 0


def test_grade_string_keys_work():
    questions = load_quiz("ransomware")
    answers = {str(i): q.correct for i, q in enumerate(questions)}
    result = grade_quiz("ransomware", answers)
    assert result.score == 5


def test_unknown_quiz_raises():
    with pytest.raises(ValueError):
        load_quiz("not-a-lesson")


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

def test_add_and_list_employees(tmpdb):
    emp_id = dbmod.add_employee("Test Person", "test@example.ma", "Ventes",
                                db_path=tmpdb)
    employees = dbmod.list_employees(db_path=tmpdb)
    assert len(employees) == 1
    assert employees[0]["name"] == "Test Person"
    assert employees[0]["id"] == emp_id
    assert dbmod.get_employee(emp_id, db_path=tmpdb)["email"] == "test@example.ma"
    assert dbmod.get_employee(9999, db_path=tmpdb) is None


def test_quiz_attempts_and_scores(tmpdb):
    e1 = dbmod.add_employee("Alice", "a@example.ma", "Ventes", db_path=tmpdb)
    e2 = dbmod.add_employee("Bob", "b@example.ma", "Ventes", db_path=tmpdb)
    dbmod.record_quiz_attempt(e1, "phishing", 5, 5, 100, db_path=tmpdb)
    dbmod.record_quiz_attempt(e1, "passwords", 3, 5, 60, db_path=tmpdb)
    dbmod.record_quiz_attempt(e2, "phishing", 2, 5, 40, db_path=tmpdb)

    attempts = dbmod.list_quiz_attempts(db_path=tmpdb)
    assert len(attempts) == 3
    assert len(dbmod.list_quiz_attempts(e1, db_path=tmpdb)) == 2

    scores = dbmod.employee_scores(db_path=tmpdb)
    alice = next(s for s in scores if s["name"] == "Alice")
    assert alice["quizzes_taken"] == 2
    assert alice["avg_percent"] == 80
    assert alice["best_percent"] == 100
    bob = next(s for s in scores if s["name"] == "Bob")
    assert bob["avg_percent"] == 40

    depts = dbmod.department_scores(db_path=tmpdb)
    assert len(depts) == 1
    assert depts[0]["department"] == "Ventes"
    assert depts[0]["employees"] == 2
    assert depts[0]["quizzes_taken"] == 3
    assert depts[0]["avg_percent"] == 67  # (100+60+40)/3 rounded


def test_seed_demo_is_idempotent(tmpdb):
    assert dbmod.seed_demo(db_path=tmpdb) is True
    assert len(dbmod.list_employees(db_path=tmpdb)) == 8
    assert len(dbmod.list_quiz_attempts(db_path=tmpdb)) == 10
    assert dbmod.seed_demo(db_path=tmpdb) is False
    assert len(dbmod.list_employees(db_path=tmpdb)) == 8


# ---------------------------------------------------------------------------
# Simulated phishing
# ---------------------------------------------------------------------------

def test_templates_are_labelled_training_simulation():
    templates = list_templates()
    assert len(templates) >= 3
    for t in templates:
        assert "TRAINING SIMULATION" in t.subject("en")
        body = t.body("en", employee_name="Test", company="Demo", sim_id=1)
        assert "TRAINING SIMULATION" in body
        assert "http://127.0.0.1:3131/sim/click/1" in body
        assert "TRAINING SIMULATION" in t.body("fr", sim_id=1)
        assert t.difficulty in ("easy", "medium", "hard")


def test_unknown_template_raises():
    with pytest.raises(ValueError):
        get_template("not-a-template")


def test_phishing_sim_and_click_tracking(tmpdb):
    emp = dbmod.add_employee("Carol", "c@example.ma", "Informatique",
                             db_path=tmpdb)
    sim_id = dbmod.create_phishing_sim("fake-invoice", emp, db_path=tmpdb)
    sim = dbmod.get_phishing_sim(sim_id, db_path=tmpdb)
    assert sim["clicked"] == 0
    per_template, overall = dbmod.phishing_stats(db_path=tmpdb)
    assert overall["sent"] == 1 and overall["clicked"] == 0
    assert overall["click_rate"] == 0

    assert dbmod.record_phishing_click(sim_id, db_path=tmpdb) is True
    # Clicking twice still counts once.
    assert dbmod.record_phishing_click(sim_id, db_path=tmpdb) is True
    sim = dbmod.get_phishing_sim(sim_id, db_path=tmpdb)
    assert sim["clicked"] == 1
    assert sim["clicked_at"]
    _, overall = dbmod.phishing_stats(db_path=tmpdb)
    assert overall["clicked"] == 1 and overall["click_rate"] == 100

    assert dbmod.record_phishing_click(9999, db_path=tmpdb) is False


# ---------------------------------------------------------------------------
# Web UI (Flask test client)
# ---------------------------------------------------------------------------

@pytest.fixture
def client(tmpdb, monkeypatch):
    import app as appmod
    monkeypatch.setattr(dbmod, "DB_PATH", tmpdb)
    monkeypatch.setattr(appmod.dbmod, "DB_PATH", tmpdb)
    appmod.app.config["TESTING"] = True
    dbmod.seed_demo(db_path=tmpdb)
    return appmod.app.test_client()


def test_index_lists_lessons(client):
    resp = client.get("/")
    assert resp.status_code == 200
    for lid in LESSON_ORDER:
        assert lid.encode() in resp.data
    assert b"KADIM Mohamed" in resp.data  # signature in footer


def test_lesson_page_renders(client):
    resp = client.get("/lesson/phishing")
    assert resp.status_code == 200
    assert b"Phishing" in resp.data
    resp = client.get("/lesson/phishing?lang=fr")
    assert resp.status_code == 200
    assert "Reconnaître".encode() in resp.data
    assert client.get("/lesson/nope").status_code == 404


def test_quiz_flow_records_score(client):
    resp = client.get("/quiz/passwords")
    assert resp.status_code == 200
    questions = load_quiz("passwords")
    form = {"employee_id": "5"}
    form.update({f"q{i}": str(q.correct) for i, q in enumerate(questions)})
    resp = client.post("/quiz/passwords", data=form)
    assert resp.status_code == 200
    assert b"5/5" in resp.data
    assert b"100%" in resp.data
    # Score was recorded for employee 5.
    attempts = dbmod.list_quiz_attempts(5)
    assert any(a["lesson_id"] == "passwords" and a["percent"] == 100
               for a in attempts)


def test_dashboard_and_report(client):
    resp = client.get("/dashboard")
    assert resp.status_code == 200
    assert b"Informatique" in resp.data
    resp = client.get("/report?format=md")
    assert resp.status_code == 200
    assert b"Per-employee scores" in resp.data
    assert b"Yasmine El Fassi" in resp.data
    resp = client.get("/report")
    assert resp.status_code == 200


def test_phishing_page_and_sim_click(client):
    resp = client.get("/phishing")
    assert resp.status_code == 200
    assert b"TRAINING SIMULATION" in resp.data
    resp = client.post("/phishing", data={"template_id": "fake-invoice",
                                          "employee_id": "1", "lang": "en"})
    assert resp.status_code == 200
    assert b"TRAINING SIMULATION" in resp.data
    assert b"No email was sent" in resp.data
    # Demo sim #5 was just created (4 seeded + 1 new).
    resp = client.get("/sim/click/5")
    assert resp.status_code == 200
    assert b"TRAINING SIMULATION" in resp.data
    sim = dbmod.get_phishing_sim(5)
    assert sim["clicked"] == 1
    assert client.get("/sim/click/9999").status_code == 404
