# AI Interview Simulator

A Flask MVP for practicing technical interviews. The app lets a candidate choose a role, skills, and difficulty, then generates questions, accepts written answers, scores each response, and produces a final report.

## Features

- Role, skills, and difficulty selection
- AI question generation through OpenAI when `OPENAI_API_KEY` is configured
- Local fallback question generation and scoring when no API key is present
- Typed-answer interview flow
- Score, strengths, weaknesses, correct answer, and improvement tips
- Final report with overall score and skill bars
- SQLite persistence through SQLAlchemy

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python app.py
```

Open `http://127.0.0.1:5000`.

## OpenAI Configuration

The project works without an API key by using the local fallback evaluator. To enable model-backed generation and evaluation:

```env
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-5.5
```

## Project Structure

```text
AI-Interview-Simulator/
├── app.py
├── config.py
├── requirements.txt
├── README.md
├── static/
│   ├── css/
│   ├── js/
│   └── images/
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── interview.html
│   └── report.html
├── models/
│   ├── database.py
│   └── interview.py
├── services/
│   ├── ai_service.py
│   ├── scoring.py
│   └── speech.py
├── prompts/
│   ├── interviewer.txt
│   └── evaluator.txt
├── uploads/
└── utils/
```

## Run Tests

```powershell
pytest
```
