from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from flask import Flask

from services.scoring import fallback_evaluate_answer, fallback_generate_questions


class AIService:
    def __init__(self, api_key: str | None, model: str, prompt_dir: Path):
        self.api_key = api_key
        self.model = model
        self.prompt_dir = prompt_dir
        self.client = self._build_client()

    @classmethod
    def from_app(cls, app: Flask) -> "AIService":
        return cls(
            api_key=app.config.get("OPENAI_API_KEY"),
            model=app.config.get("OPENAI_MODEL", "gpt-5.5"),
            prompt_dir=Path(app.root_path) / "prompts",
        )

    def generate_questions(
        self,
        role: str,
        skills: list[str],
        difficulty: str,
        count: int = 3,
    ) -> list[dict[str, str]]:
        if self.client is None:
            return fallback_generate_questions(role, skills, difficulty, count)

        instructions = self._read_prompt("interviewer.txt")
        request_payload = {
            "role": role,
            "skills": skills,
            "difficulty": difficulty,
            "question_count": count,
        }

        try:
            output = self._call_model(instructions, json.dumps(request_payload))
            parsed = self._parse_json(output)
            questions = parsed.get("questions", parsed)
            return self._normalize_questions(questions, skills, count)
        except Exception:
            return fallback_generate_questions(role, skills, difficulty, count)

    def evaluate_answer(
        self,
        question: str,
        answer: str,
        skill: str,
        difficulty: str,
        expected_answer: str,
    ) -> dict[str, Any]:
        if self.client is None:
            return fallback_evaluate_answer(question, answer, skill, difficulty, expected_answer)

        instructions = self._read_prompt("evaluator.txt")
        request_payload = {
            "skill": skill,
            "difficulty": difficulty,
            "question": question,
            "candidate_answer": answer,
            "reference_answer": expected_answer,
        }

        try:
            output = self._call_model(instructions, json.dumps(request_payload))
            parsed = self._parse_json(output)
            return self._normalize_evaluation(parsed, question, answer, skill, difficulty, expected_answer)
        except Exception:
            return fallback_evaluate_answer(question, answer, skill, difficulty, expected_answer)

    def _build_client(self):
        if not self.api_key:
            return None
        try:
            from openai import OpenAI

            return OpenAI(api_key=self.api_key)
        except Exception:
            return None

    def _call_model(self, instructions: str, input_text: str) -> str:
        response = self.client.responses.create(
            model=self.model,
            instructions=instructions,
            input=input_text,
        )
        output_text = getattr(response, "output_text", None)
        if output_text:
            return output_text

        chunks = []
        for item in getattr(response, "output", []) or []:
            for content in getattr(item, "content", []) or []:
                text = getattr(content, "text", None)
                if text:
                    chunks.append(text)
        return "\n".join(chunks)

    def _read_prompt(self, filename: str) -> str:
        prompt_path = self.prompt_dir / filename
        return prompt_path.read_text(encoding="utf-8")

    def _parse_json(self, raw_output: str) -> Any:
        raw_output = raw_output.strip()
        if raw_output.startswith("```"):
            raw_output = re.sub(r"^```(?:json)?", "", raw_output).strip()
            raw_output = re.sub(r"```$", "", raw_output).strip()

        try:
            return json.loads(raw_output)
        except json.JSONDecodeError:
            match = re.search(r"(\{.*\}|\[.*\])", raw_output, flags=re.DOTALL)
            if not match:
                raise
            return json.loads(match.group(1))

    def _normalize_questions(
        self,
        questions: Any,
        skills: list[str],
        count: int,
    ) -> list[dict[str, str]]:
        if not isinstance(questions, list):
            raise ValueError("Question payload must be a list.")

        normalized = []
        for index, item in enumerate(questions[:count]):
            if not isinstance(item, dict):
                continue
            skill = str(item.get("skill") or skills[index % len(skills)]).strip()
            question = str(item.get("question") or item.get("text") or "").strip()
            expected_answer = str(
                item.get("expected_answer")
                or item.get("correct_answer")
                or item.get("reference_answer")
                or ""
            ).strip()
            if question and expected_answer:
                normalized.append(
                    {
                        "skill": skill,
                        "question": question,
                        "expected_answer": expected_answer,
                    }
                )

        if len(normalized) < count:
            fallback = fallback_generate_questions("Candidate", skills, "Medium", count)
            normalized.extend(fallback[len(normalized) : count])
        return normalized[:count]

    def _normalize_evaluation(
        self,
        parsed: dict[str, Any],
        question: str,
        answer: str,
        skill: str,
        difficulty: str,
        expected_answer: str,
    ) -> dict[str, Any]:
        fallback = fallback_evaluate_answer(question, answer, skill, difficulty, expected_answer)
        score = parsed.get("score", fallback["score"])

        try:
            score = float(score)
        except (TypeError, ValueError):
            score = fallback["score"]

        return {
            "score": max(0, min(10, round(score, 1))),
            "strengths": self._list_value(parsed.get("strengths"), fallback["strengths"]),
            "weaknesses": self._list_value(parsed.get("weaknesses"), fallback["weaknesses"]),
            "correct_answer": str(
                parsed.get("correct_answer") or parsed.get("reference_answer") or expected_answer
            ),
            "improvement_tips": self._list_value(
                parsed.get("improvement_tips") or parsed.get("suggestions"),
                fallback["improvement_tips"],
            ),
        }

    def _list_value(self, value: Any, fallback: list[str]) -> list[str]:
        if isinstance(value, list):
            cleaned = [str(item).strip() for item in value if str(item).strip()]
            return cleaned or fallback
        if isinstance(value, str) and value.strip():
            return [value.strip()]
        return fallback
