from app import create_app
from models.database import db
from sqlalchemy import text


class TestConfig:
    TESTING = True
    SECRET_KEY = "test"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    OPENAI_API_KEY = None
    OPENAI_MODEL = "gpt-5.5"
    QUESTION_COUNT = 3


def test_full_interview_flow():
    app = create_app(TestConfig)

    with app.test_client() as client:
        start_response = client.post(
            "/start",
            data={
                "candidate_name": "Test Candidate",
                "role": "Backend Developer",
                "skills": ["Python", "Flask"],
                "difficulty": "Medium",
            },
            follow_redirects=False,
        )

        assert start_response.status_code == 302
        interview_path = start_response.headers["Location"]
        assert "/interview/" in interview_path

        interview_response = client.get(interview_path)
        assert interview_response.status_code == 200
        assert b"Backend Developer" in interview_response.data

        with app.app_context():
            rows = db.session.execute(text("select id from questions")).fetchall()
            assert len(rows) == 3
            answers = {
                f"answer_{row.id}": (
                    "This answer explains the concept, gives a practical example, "
                    "and mentions production trade-offs clearly."
                )
                for row in rows
            }

        submit_response = client.post(
            f"{interview_path}/submit",
            data=answers,
            follow_redirects=False,
        )

        assert submit_response.status_code == 302
        assert "/report/" in submit_response.headers["Location"]

        report_response = client.get(submit_response.headers["Location"])
        assert report_response.status_code == 200
        assert b"Final Report" in report_response.data
        assert b"Overall Score" in report_response.data
