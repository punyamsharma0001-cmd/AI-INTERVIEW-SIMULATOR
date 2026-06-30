from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, abort, flash, redirect, render_template, request, url_for

from config import Config
from models.database import db
from models.interview import Answer, Interview, Question, Score, User
from services.ai_service import AIService
from services.scoring import build_report_breakdown


def create_app(config_object: type[Config] = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_object)

    db.init_app(app)

    with app.app_context():
        db.create_all()

    @app.context_processor
    def inject_globals() -> dict[str, int | str]:
        return {
            "current_year": datetime.now(timezone.utc).year,
            "app_name": "AI Interview Simulator",
        }

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.post("/start")
    def start_interview():
        role = request.form.get("role", "").strip()
        if role == "__custom__":
            role = request.form.get("custom_role", "").strip()

        selected_skills = [skill.strip() for skill in request.form.getlist("skills") if skill.strip()]
        custom_skill = request.form.get("custom_skill", "").strip()
        if custom_skill:
            selected_skills.extend(
                skill.strip() for skill in custom_skill.split(",") if skill.strip()
            )

        difficulty = request.form.get("difficulty", "").strip()
        candidate_name = request.form.get("candidate_name", "").strip() or "Guest Candidate"

        errors = []
        if not role:
            errors.append("Choose a role.")
        if not selected_skills:
            errors.append("Choose at least one skill.")
        if difficulty not in {"Easy", "Medium", "Hard"}:
            errors.append("Choose a difficulty.")

        if errors:
            for error in errors:
                flash(error, "error")
            return redirect(url_for("index"))

        user = User(name=candidate_name)
        interview = Interview(
            user=user,
            role=role,
            difficulty=difficulty,
            skills_json=json.dumps(selected_skills),
            status="in_progress",
        )
        db.session.add(interview)
        db.session.flush()

        ai_service = AIService.from_app(app)
        generated_questions = ai_service.generate_questions(
            role=role,
            skills=selected_skills,
            difficulty=difficulty,
            count=app.config["QUESTION_COUNT"],
        )

        for position, item in enumerate(generated_questions, start=1):
            question = Question(
                interview=interview,
                position=position,
                skill=item["skill"],
                text=item["question"],
                expected_answer=item["expected_answer"],
            )
            db.session.add(question)

        db.session.commit()
        return redirect(url_for("interview", interview_id=interview.id))

    @app.get("/interview/<int:interview_id>")
    def interview(interview_id: int):
        interview_record = _get_interview_or_404(interview_id)
        if interview_record.status == "completed":
            return redirect(url_for("report", interview_id=interview_record.id))

        return render_template("interview.html", interview=interview_record)

    @app.post("/interview/<int:interview_id>/submit")
    def submit_interview(interview_id: int):
        interview_record = _get_interview_or_404(interview_id)
        if interview_record.status == "completed":
            return redirect(url_for("report", interview_id=interview_record.id))

        ai_service = AIService.from_app(app)

        for question in interview_record.questions:
            candidate_answer = request.form.get(f"answer_{question.id}", "").strip()
            answer = Answer(question=question, text=candidate_answer)
            db.session.add(answer)
            db.session.flush()

            evaluation = ai_service.evaluate_answer(
                question=question.text,
                answer=candidate_answer,
                skill=question.skill,
                difficulty=interview_record.difficulty,
                expected_answer=question.expected_answer,
            )

            score = Score(
                interview=interview_record,
                question=question,
                answer=answer,
                score=evaluation["score"],
                strengths=_as_lines(evaluation["strengths"]),
                weaknesses=_as_lines(evaluation["weaknesses"]),
                correct_answer=evaluation["correct_answer"],
                improvement_tips=_as_lines(evaluation["improvement_tips"]),
            )
            db.session.add(score)

        average_score = _average_score(interview_record)
        interview_record.overall_score = round(average_score * 10)
        interview_record.status = "completed"
        interview_record.completed_at = datetime.now(timezone.utc)
        db.session.commit()

        return redirect(url_for("report", interview_id=interview_record.id))

    @app.get("/report/<int:interview_id>")
    def report(interview_id: int):
        interview_record = _get_interview_or_404(interview_id)
        if interview_record.status != "completed":
            return redirect(url_for("interview", interview_id=interview_record.id))

        report_data = build_report_breakdown(interview_record)
        return render_template("report.html", interview=interview_record, report=report_data)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app


def _get_interview_or_404(interview_id: int) -> Interview:
    interview_record = db.session.get(Interview, interview_id)
    if interview_record is None:
        abort(404)
    return interview_record


def _average_score(interview: Interview) -> float:
    scores = [score.score for score in interview.scores]
    if not scores:
        return 0.0
    return sum(scores) / len(scores)


def _as_lines(value: list[str] | str) -> str:
    if isinstance(value, list):
        return "\n".join(f"- {item}" for item in value if item)
    return value


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
