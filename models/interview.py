from __future__ import annotations

import json
from datetime import datetime, timezone

from models.database import db


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, default="Guest Candidate")
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    interviews = db.relationship(
        "Interview",
        back_populates="user",
        cascade="all, delete-orphan",
    )


class Interview(db.Model):
    __tablename__ = "interviews"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    role = db.Column(db.String(160), nullable=False)
    skills_json = db.Column(db.Text, nullable=False)
    difficulty = db.Column(db.String(40), nullable=False)
    status = db.Column(db.String(40), nullable=False, default="in_progress")
    overall_score = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    completed_at = db.Column(db.DateTime)

    user = db.relationship("User", back_populates="interviews")
    questions = db.relationship(
        "Question",
        back_populates="interview",
        cascade="all, delete-orphan",
        order_by="Question.position",
    )
    scores = db.relationship(
        "Score",
        back_populates="interview",
        cascade="all, delete-orphan",
    )

    @property
    def skills(self) -> list[str]:
        try:
            values = json.loads(self.skills_json)
        except (TypeError, json.JSONDecodeError):
            return []
        return values if isinstance(values, list) else []


class Question(db.Model):
    __tablename__ = "questions"

    id = db.Column(db.Integer, primary_key=True)
    interview_id = db.Column(db.Integer, db.ForeignKey("interviews.id"), nullable=False)
    position = db.Column(db.Integer, nullable=False)
    skill = db.Column(db.String(100), nullable=False)
    text = db.Column(db.Text, nullable=False)
    expected_answer = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    interview = db.relationship("Interview", back_populates="questions")
    answer = db.relationship(
        "Answer",
        back_populates="question",
        cascade="all, delete-orphan",
        uselist=False,
    )
    score = db.relationship(
        "Score",
        back_populates="question",
        cascade="all, delete-orphan",
        uselist=False,
    )


class Answer(db.Model):
    __tablename__ = "answers"

    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id"), nullable=False)
    text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    question = db.relationship("Question", back_populates="answer")
    score = db.relationship(
        "Score",
        back_populates="answer",
        cascade="all, delete-orphan",
        uselist=False,
    )


class Score(db.Model):
    __tablename__ = "scores"

    id = db.Column(db.Integer, primary_key=True)
    interview_id = db.Column(db.Integer, db.ForeignKey("interviews.id"), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id"), nullable=False)
    answer_id = db.Column(db.Integer, db.ForeignKey("answers.id"), nullable=False)
    score = db.Column(db.Float, nullable=False)
    strengths = db.Column(db.Text, nullable=False)
    weaknesses = db.Column(db.Text, nullable=False)
    correct_answer = db.Column(db.Text, nullable=False)
    improvement_tips = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    interview = db.relationship("Interview", back_populates="scores")
    question = db.relationship("Question", back_populates="score")
    answer = db.relationship("Answer", back_populates="score")
