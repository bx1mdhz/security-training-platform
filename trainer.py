#!/usr/bin/env python3
"""Employee Security Training Platform — core logic.

Lessons are bundled Markdown files (lessons/*.md) in French and English.
Quizzes are bundled JSON files (lessons/*_quiz.json), 5 questions each.
Pure logic, no web code here — the Flask UI (app.py) and the CLI
(training_tool.py) both use this module.
"""
import html
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

LESSONS_DIR = Path(__file__).parent / "lessons"

LESSON_ORDER = ["phishing", "passwords", "usb", "wifi", "ransomware"]


@dataclass
class Lesson:
    id: str
    title_en: str
    title_fr: str
    duration_min: int
    body_en: str
    body_fr: str

    def title(self, lang="en"):
        return self.title_fr if lang == "fr" else self.title_en

    def body(self, lang="en"):
        return self.body_fr if lang == "fr" else self.body_en

    def body_html(self, lang="en"):
        """Minimal Markdown -> HTML for the lesson body (safe, escaped)."""
        text = self.body(lang)
        out = []
        for line in text.splitlines():
            line = line.rstrip()
            if not line:
                continue
            if line.startswith("**") and line.endswith("**") and len(line) > 4:
                out.append(f"<p><strong>{html.escape(line.strip('*'))}</strong></p>")
            elif line.startswith("# "):
                out.append(f"<h3>{html.escape(line[2:])}</h3>")
            elif line.startswith("## "):
                out.append(f"<h4>{html.escape(line[3:])}</h4>")
            elif re.match(r"^\d+\.\s", line):
                out.append(f"<p>{html.escape(line)}</p>")
            elif line.startswith("- "):
                out.append(f"<p>&bull; {html.escape(line[2:])}</p>")
            else:
                out.append(f"<p>{html.escape(line)}</p>")
        return "\n".join(out)


@dataclass
class Question:
    question_en: str
    question_fr: str
    options_en: list
    options_fr: list
    correct: int
    explanation_en: str
    explanation_fr: str

    def question(self, lang="en"):
        return self.question_fr if lang == "fr" else self.question_en

    def options(self, lang="en"):
        return self.options_fr if lang == "fr" else self.options_en

    def explanation(self, lang="en"):
        return self.explanation_fr if lang == "fr" else self.explanation_en


@dataclass
class QuizResult:
    lesson_id: str
    score: int
    total: int
    percent: int
    details: list = field(default_factory=list)  # per question: correct bool, chosen

    def passed(self, threshold=60):
        return self.percent >= threshold


def _parse_lesson(path: Path) -> Lesson:
    text = path.read_text(encoding="utf-8")
    # Front matter sits between the first two --- lines.
    if not text.startswith("---\n"):
        raise ValueError(f"Lesson file {path.name} is missing front matter")
    front, _, body = text[4:].partition("\n---\n")
    meta = {}
    for line in front.splitlines():
        if ":" in line:
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    en = fr = ""
    current = None
    for line in body.splitlines():
        if line.strip() == "## EN":
            current = "en"
            continue
        if line.strip() == "## FR":
            current = "fr"
            continue
        if current == "en":
            en += line + "\n"
        elif current == "fr":
            fr += line + "\n"
    return Lesson(
        id=meta.get("id", path.stem),
        title_en=meta.get("title_en", path.stem),
        title_fr=meta.get("title_fr", path.stem),
        duration_min=int(meta.get("duration_min", 5)),
        body_en=en.strip(),
        body_fr=fr.strip(),
    )


def load_lessons():
    """Load all bundled lessons, in the fixed display order."""
    lessons = {}
    for path in sorted(LESSONS_DIR.glob("*.md")):
        lesson = _parse_lesson(path)
        lessons[lesson.id] = lesson
    return [lessons[lid] for lid in LESSON_ORDER if lid in lessons]


def get_lesson(lesson_id):
    path = LESSONS_DIR / f"{lesson_id}.md"
    if not path.is_file():
        raise ValueError(f"Unknown lesson: {lesson_id}")
    return _parse_lesson(path)


def load_quiz(lesson_id):
    """Load the 5-question quiz for a lesson (raises ValueError if missing)."""
    path = LESSONS_DIR / f"{lesson_id}_quiz.json"
    if not path.is_file():
        raise ValueError(f"No quiz for lesson: {lesson_id}")
    data = json.loads(path.read_text(encoding="utf-8"))
    questions = [Question(**q) for q in data["questions"]]
    if len(questions) != 5:
        raise ValueError(f"Quiz {lesson_id} must have 5 questions, has {len(questions)}")
    for q in questions:
        if len(q.options_en) != 4 or len(q.options_fr) != 4:
            raise ValueError(f"Quiz {lesson_id}: every question needs 4 options")
        if not 0 <= q.correct < 4:
            raise ValueError(f"Quiz {lesson_id}: correct index out of range")
    return questions


def grade_quiz(lesson_id, answers):
    """Grade a quiz.

    answers: dict mapping question index (int or str) -> chosen option index.
    Returns a QuizResult (score out of 5, percent 0-100).
    """
    questions = load_quiz(lesson_id)
    score = 0
    details = []
    for i, q in enumerate(questions):
        raw = answers.get(i, answers.get(str(i)))
        try:
            chosen = int(raw)
        except (TypeError, ValueError):
            chosen = None
        correct = chosen == q.correct
        if correct:
            score += 1
        details.append({"question": i, "chosen": chosen,
                        "correct_answer": q.correct, "correct": correct})
    total = len(questions)
    return QuizResult(lesson_id=lesson_id, score=score, total=total,
                      percent=round(100 * score / total), details=details)
