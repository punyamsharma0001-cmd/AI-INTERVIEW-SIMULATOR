from __future__ import annotations

import re
from collections import defaultdict
from typing import Any


QUESTION_BANK = {
    "python": [
        {
            "question": "Explain decorators in Python and give one practical use case.",
            "expected_answer": "Decorators wrap a function or class to extend behavior without changing the original source. They are commonly used for logging, authentication, caching, validation, and Flask route registration.",
        },
        {
            "question": "What is the difference between a list, tuple, and set in Python?",
            "expected_answer": "A list is ordered and mutable, a tuple is ordered and immutable, and a set is mutable but unordered with unique values. The right choice depends on mutability, uniqueness, and lookup needs.",
        },
        {
            "question": "How does exception handling work in Python?",
            "expected_answer": "Python uses try, except, else, and finally blocks. Specific exceptions should be caught, cleanup belongs in finally, and exceptions can be raised to signal invalid states.",
        },
    ],
    "java": [
        {
            "question": "Explain the difference between an interface and an abstract class in Java.",
            "expected_answer": "An interface defines a contract that classes implement, while an abstract class can share state, constructors, and partial implementation. Interfaces support multiple inheritance of type.",
        },
        {
            "question": "What is the role of the JVM in Java applications?",
            "expected_answer": "The JVM runs Java bytecode, manages memory, performs garbage collection, and provides portability across operating systems that have a compatible JVM.",
        },
    ],
    "sql": [
        {
            "question": "Explain the difference between INNER JOIN and LEFT JOIN.",
            "expected_answer": "INNER JOIN returns rows with matches in both tables. LEFT JOIN returns all rows from the left table plus matching right-table rows, using nulls when there is no match.",
        },
        {
            "question": "How would you optimize a slow SQL query?",
            "expected_answer": "Inspect the execution plan, add or adjust indexes, avoid unnecessary selected columns, filter early, reduce joins or subqueries when possible, and check data distribution.",
        },
    ],
    "flask": [
        {
            "question": "How does routing work in Flask?",
            "expected_answer": "Flask maps URL rules to view functions using decorators or route registration. A request hits the matching route, runs the view, and returns a response.",
        },
        {
            "question": "What is the purpose of blueprints in Flask?",
            "expected_answer": "Blueprints organize related routes, templates, static files, and handlers so larger Flask apps can be split into reusable modules.",
        },
    ],
    "rest": [
        {
            "question": "Explain REST API design and the role of HTTP methods.",
            "expected_answer": "REST models resources with URLs and uses HTTP methods such as GET, POST, PUT, PATCH, and DELETE. Good APIs use stateless requests, clear status codes, idempotency where appropriate, and consistent representations.",
        },
        {
            "question": "What does idempotency mean in REST?",
            "expected_answer": "An idempotent operation can be called multiple times with the same effect as one call. GET, PUT, and DELETE are normally idempotent, while POST usually is not.",
        },
    ],
    "oop": [
        {
            "question": "Explain encapsulation, inheritance, and polymorphism.",
            "expected_answer": "Encapsulation hides internal state behind methods, inheritance reuses behavior through parent-child relationships, and polymorphism lets different types respond to the same interface.",
        },
    ],
    "problem solving": [
        {
            "question": "How would you debug a production issue that only happens sometimes?",
            "expected_answer": "Start by defining symptoms, checking logs and metrics, reproducing safely, narrowing recent changes, adding targeted instrumentation, testing hypotheses, and rolling back if user impact is high.",
        },
    ],
}

SKILL_KEYWORDS = {
    "python": {"decorator", "mutable", "immutable", "exception", "function", "class", "list", "tuple", "set"},
    "java": {"jvm", "bytecode", "interface", "abstract", "class", "garbage", "inheritance"},
    "sql": {"join", "index", "query", "table", "filter", "execution", "left", "inner"},
    "flask": {"route", "request", "response", "blueprint", "view", "decorator", "template"},
    "rest": {"resource", "http", "method", "status", "stateless", "idempotent", "get", "post"},
    "oop": {"encapsulation", "inheritance", "polymorphism", "class", "object", "interface"},
    "problem solving": {"debug", "logs", "metrics", "hypothesis", "reproduce", "rollback"},
}


def fallback_generate_questions(
    role: str,
    skills: list[str],
    difficulty: str,
    count: int,
) -> list[dict[str, str]]:
    normalized_skills = skills or ["Problem Solving"]
    questions: list[dict[str, str]] = []

    for index in range(count):
        skill = normalized_skills[index % len(normalized_skills)]
        bank = _bank_for_skill(skill)
        item = bank[(index // max(len(normalized_skills), 1)) % len(bank)]
        questions.append(
            {
                "skill": skill,
                "question": _difficulty_question(item["question"], role, difficulty),
                "expected_answer": item["expected_answer"],
            }
        )

    return questions


def fallback_evaluate_answer(
    question: str,
    answer: str,
    skill: str,
    difficulty: str,
    expected_answer: str,
) -> dict[str, Any]:
    answer_text = answer.strip()
    if not answer_text:
        return {
            "score": 0,
            "strengths": ["No answer was submitted."],
            "weaknesses": ["The response does not demonstrate the requested concept."],
            "correct_answer": expected_answer,
            "improvement_tips": ["Write a concise answer with the definition, key trade-offs, and one example."],
        }

    answer_tokens = set(_tokenize(answer_text))
    expected_tokens = set(_tokenize(expected_answer))
    keyword_tokens = _keywords_for_skill(skill) | {token for token in expected_tokens if len(token) > 5}

    matched = answer_tokens & keyword_tokens
    coverage = len(matched) / max(len(keyword_tokens), 1)
    length_score = min(len(answer_text.split()) / 45, 1.0)
    structure_score = 1.0 if any(marker in answer_text.lower() for marker in ["for example", "because", "first", "then"]) else 0.4

    raw_score = 2.0 + (coverage * 4.5) + (length_score * 2.0) + structure_score
    if difficulty == "Hard":
        raw_score -= 0.8
    elif difficulty == "Easy":
        raw_score += 0.4

    score = round(max(1.0, min(10.0, raw_score)), 1)
    missing = sorted((keyword_tokens - answer_tokens))[:4]

    strengths = []
    if length_score > 0.55:
        strengths.append("The response gives enough detail to judge understanding.")
    if matched:
        strengths.append(f"It covers relevant terms such as {', '.join(sorted(matched)[:3])}.")
    if structure_score > 0.5:
        strengths.append("The answer has some structure or explanation flow.")
    if not strengths:
        strengths.append("The answer makes an attempt at the topic.")

    weaknesses = []
    if missing:
        weaknesses.append(f"It should mention or clarify: {', '.join(missing)}.")
    if length_score < 0.45:
        weaknesses.append("The answer is too brief for a confident technical evaluation.")
    if structure_score <= 0.5:
        weaknesses.append("It would be stronger with an example or step-by-step reasoning.")

    return {
        "score": score,
        "strengths": strengths,
        "weaknesses": weaknesses or ["No major weakness detected for this level."],
        "correct_answer": expected_answer,
        "improvement_tips": [
            "Start with a direct definition, then add one practical example.",
            "Include the key terms an interviewer expects for this topic.",
            "Close with a trade-off, edge case, or production consideration.",
        ],
    }


def build_report_breakdown(interview) -> dict[str, Any]:
    scores = list(interview.scores)
    if not scores:
        return {"overall": 0, "bars": [], "average": 0}

    by_skill: dict[str, list[float]] = defaultdict(list)
    answer_lengths = []
    for score in scores:
        by_skill[score.question.skill].append(score.score)
        answer_lengths.append(len(score.answer.text.split()))

    average = sum(score.score for score in scores) / len(scores)
    bars = []
    for skill, skill_scores in by_skill.items():
        skill_average = sum(skill_scores) / len(skill_scores)
        bars.append(
            {
                "label": skill,
                "score": round(skill_average, 1),
                "percent": round(skill_average * 10),
            }
        )

    communication_modifier = min(sum(answer_lengths) / max(len(answer_lengths), 1) / 55, 1)
    communication_score = round(min(10, (average * 0.75) + (communication_modifier * 2.5)), 1)

    bars.extend(
        [
            {
                "label": "Problem Solving",
                "score": round(average, 1),
                "percent": round(average * 10),
            },
            {
                "label": "Communication",
                "score": communication_score,
                "percent": round(communication_score * 10),
            },
        ]
    )

    return {
        "overall": round(average * 10),
        "average": round(average, 1),
        "bars": bars,
    }


def _bank_for_skill(skill: str) -> list[dict[str, str]]:
    key = _canonical_skill(skill)
    return QUESTION_BANK.get(key, QUESTION_BANK["problem solving"])


def _keywords_for_skill(skill: str) -> set[str]:
    return SKILL_KEYWORDS.get(_canonical_skill(skill), SKILL_KEYWORDS["problem solving"])


def _canonical_skill(skill: str) -> str:
    value = skill.lower().strip()
    if "rest" in value or "api" in value:
        return "rest"
    if "object" in value or value == "oop":
        return "oop"
    for key in QUESTION_BANK:
        if key in value:
            return key
    return "problem solving"


def _difficulty_question(question: str, role: str, difficulty: str) -> str:
    if difficulty == "Hard":
        return f"For a {role}, {question} Include trade-offs and a production concern."
    if difficulty == "Medium":
        return f"For a {role}, {question} Add a practical example."
    return question


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z][a-zA-Z0-9_]+", text.lower())
