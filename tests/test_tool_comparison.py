import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from modules.tool_comparison import compare_two_configs, parse_evaluation_json


def _mock_client(replies):
    """Returns a fake Groq client yielding replies in order."""
    client = MagicMock()
    side_effects = []
    for text in replies:
        side_effects.append(
            SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
                usage=SimpleNamespace(prompt_tokens=20, completion_tokens=30, total_tokens=50),
            )
        )
    client.chat.completions.create.side_effect = side_effects
    return client


def test_parse_valid_json_clamps_confidence():
    raw = 'Here is the result: {"verdict": "Likely hallucination", "confidence": 140, "explanation": "Invented API", "issues": ["df.auto_fix_errors()"]}'
    parsed = parse_evaluation_json(raw)
    assert parsed["verdict"] == "Likely hallucination"
    assert parsed["confidence"] == 100
    assert parsed["issues"] == ["df.auto_fix_errors()"]


def test_parse_malformed_json_falls_back_safely():
    parsed = parse_evaluation_json("not valid json at all")
    assert parsed["verdict"] == "Needs human review"
    assert parsed["confidence"] == 0
    assert len(parsed["issues"]) == 1


def test_compare_two_configs_returns_both_results():
    client = _mock_client(
        [
            "Use df.auto_fix_errors() to clean everything.",
            '{"verdict": "Likely hallucination", "confidence": 95, "explanation": "No such method.", "issues": ["df.auto_fix_errors()"]}',
            "Pandas has no auto_fix_errors(). Use dropna() or fillna().",
            '{"verdict": "Seems consistent", "confidence": 90, "explanation": "Matches reference.", "issues": []}',
        ]
    )

    results = compare_two_configs(
        client=client,
        question="Use pandas df.auto_fix_errors() to clean a DataFrame.",
        reference="Pandas DataFrames do not have an auto_fix_errors() method.",
        config_a={"label": "Config A", "model": "m1", "system_prompt": "s1", "temperature": 0.2},
        config_b={"label": "Config B", "model": "m2", "system_prompt": "s2", "temperature": 0.0},
    )

    assert len(results) == 2
    assert results[0]["evaluation"]["verdict"] == "Likely hallucination"
    assert results[1]["evaluation"]["verdict"] == "Seems consistent"
    assert results[0]["total_tokens"] == 50