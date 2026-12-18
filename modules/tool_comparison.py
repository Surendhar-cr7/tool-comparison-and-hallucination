import json
import os
import time
from typing import Any

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

DEFAULT_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

# Add or swap any Groq-hosted models you want to compare side by side.
AVAILABLE_MODELS = [
    DEFAULT_MODEL,
    "llama-3.1-8b-instant",
    "mixtral-8x7b-32768",
]

PROMPT_PRESETS = {
    "Standard Assistant": "You are a helpful programming assistant.",
    "Strict / Cautious": (
        "You are a cautious programming assistant. Never invent APIs, methods, "
        "or library functions. If something does not exist, say so plainly and "
        "give the documented alternative."
    ),
    "Concise Code Only": (
        "Answer briefly with verified code and a one-line explanation. "
        "If an API does not exist, state that first."
    ),
}


def get_client() -> Groq:
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError(
            "GROQ_API_KEY is missing. Add it to your .env file or Streamlit Secrets."
        )
    return Groq(api_key=key)


def run_single_config(
    client: Groq,
    model: str,
    system_prompt: str,
    question: str,
    temperature: float = 0.2,
) -> dict[str, Any]:
    start = time.perf_counter()
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
        temperature=temperature,
    )
    latency_s = round(time.perf_counter() - start, 2)
    usage = response.usage

    return {
        "model": model,
        "system_prompt": system_prompt,
        "temperature": temperature,
        "answer": response.choices[0].message.content or "",
        "latency_s": latency_s,
        "prompt_tokens": usage.prompt_tokens if usage else 0,
        "completion_tokens": usage.completion_tokens if usage else 0,
        "total_tokens": usage.total_tokens if usage else 0,
    }


def evaluate_against_reference(
    client: Groq,
    question: str,
    reference: str,
    answer: str,
    evaluator_model: str = DEFAULT_MODEL,
) -> dict[str, Any]:
    prompt = f"""Assess the AI answer against the reference information.
Return ONLY valid JSON with keys: verdict, confidence, explanation, issues.
verdict must be one of: 'Likely hallucination', 'Seems consistent', 'Needs human review'.
confidence must be an integer from 0 to 100.
issues must be a JSON array of short strings.
If the answer asserts a nonexistent API/method or contradicts the reference, use 'Likely hallucination'.

Question: {question}
Reference information: {reference}
AI answer: {answer}"""

    raw = client.chat.completions.create(
        model=evaluator_model,
        messages=[
            {
                "role": "system",
                "content": "You are a cautious technical answer evaluator. Never claim certainty beyond the supplied evidence.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.0,
    ).choices[0].message.content or ""

    return parse_evaluation_json(raw)


def parse_evaluation_json(raw: str) -> dict[str, Any]:
    valid_verdicts = {"Likely hallucination", "Seems consistent", "Needs human review"}
    try:
        data = json.loads(raw[raw.find("{") : raw.rfind("}") + 1])
        if data.get("verdict") not in valid_verdicts:
            raise ValueError("Unexpected verdict")
        return {
            "verdict": data["verdict"],
            "confidence": max(0, min(100, int(data.get("confidence", 0)))),
            "explanation": str(data.get("explanation", "")),
            "issues": [str(i) for i in data.get("issues", [])],
        }
    except (ValueError, TypeError, json.JSONDecodeError):
        return {
            "verdict": "Needs human review",
            "confidence": 0,
            "explanation": "Evaluator did not return valid structured JSON. Review manually.",
            "issues": [raw[:300]],
        }


def compare_two_configs(
    client: Groq,
    question: str,
    reference: str,
    config_a: dict[str, Any],
    config_b: dict[str, Any],
    evaluator_model: str = DEFAULT_MODEL,
) -> list[dict[str, Any]]:
    results = []
    for cfg in (config_a, config_b):
        run = run_single_config(
            client=client,
            model=cfg["model"],
            system_prompt=cfg["system_prompt"],
            question=question,
            temperature=cfg["temperature"],
        )
        evaluation = evaluate_against_reference(
            client=client,
            question=question,
            reference=reference,
            answer=run["answer"],
            evaluator_model=evaluator_model,
        )
        results.append({**run, "label": cfg["label"], "evaluation": evaluation})
    return results