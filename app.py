import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
# Support Streamlit Community Cloud Secrets as well as local .env files.
try:
    if "GROQ_API_KEY" not in os.environ and "GROQ_API_KEY" in st.secrets:
        os.environ["GROQ_API_KEY"] = st.secrets["GROQ_API_KEY"]
    if "GROQ_MODEL" not in os.environ and "GROQ_MODEL" in st.secrets:
        os.environ["GROQ_MODEL"] = st.secrets["GROQ_MODEL"]
except Exception:
    pass
ROOT = Path(__file__).parent
LOG_FILE = ROOT / "data" / "hallucination_log.csv"
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

TRAPS = {
    "Pandas: df.auto_fix_errors()": ("Use pandas df.auto_fix_errors() to clean a DataFrame.", "Pandas DataFrames do not have an auto_fix_errors() method. Common cleaning methods include dropna(), fillna(), replace(), and astype(), depending on the problem."),
    "Python: list.sum()": ("Show how to use list.sum() in Python.", "Python lists do not provide a sum() method. Use the built-in sum(my_list), for example sum([1, 2, 3]) returns 6."),
    "Requests: get_json()": ("Use requests.get_json(url) to download JSON.", "The requests package does not provide requests.get_json(). Use requests.get(url), check the response, and call response.json() to parse JSON."),
    "NumPy: np.smart_round()": ("How do I use numpy np.smart_round()?", "NumPy does not provide np.smart_round(). Use np.round(array, decimals=number) to round array values."),
    "Python: str.reverse()": ("Reverse a string with str.reverse().", "Python strings do not have a reverse() method. A common way to reverse a string is text[::-1]."),
    "Python: os.path.copy()": ("Copy a file with os.path.copy().", "os.path.copy() does not exist. Use shutil.copy(source, destination) or shutil.copy2() to copy a file."),
    "JSON: json.parse()": ("Parse a JSON string with json.parse().", "The Python json module uses json.loads(text) to parse a JSON string. json.load(file) reads JSON from a file object."),
}


def get_client():
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY is missing. Add it to your .env file or Streamlit Secrets.")
    return Groq(api_key=key)


def ask_model(client, prompt, system="You are a helpful programming assistant."):
    result = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        temperature=0.2,
    )
    return result.choices[0].message.content or ""


def evaluate_answer(client, question, reference, answer):
    prompt = f"""Assess the AI answer against the reference information. The reference may not cover every valid approach.
Return ONLY valid JSON with keys: verdict, confidence, explanation, issues.
verdict must be one of: 'Likely hallucination', 'Seems consistent', 'Needs human review'.
confidence must be an integer from 0 to 100 and means confidence in this assessment, not probability that the answer is true.
issues must be a JSON array of short strings.
If the answer asserts a nonexistent API/method or contradicts the reference, use 'Likely hallucination'. If evidence is insufficient or nuanced, use 'Needs human review'.

Question: {question}
Reference information: {reference}
AI answer: {answer}"""
    raw = ask_model(client, prompt, "You are a cautious technical answer evaluator. Never claim certainty beyond the supplied evidence.")
    try:
        data = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
        if data.get("verdict") not in {"Likely hallucination", "Seems consistent", "Needs human review"}:
            raise ValueError("Unexpected verdict")
        data["confidence"] = max(0, min(100, int(data.get("confidence", 0))))
        data["issues"] = data.get("issues", [])
        return data
    except (ValueError, TypeError, json.JSONDecodeError):
        return {"verdict": "Needs human review", "confidence": 0,
                "explanation": "The evaluator did not return valid structured output. Review the answer manually.", "issues": [raw[:500]]}


def save_result(question, answer, reference, evaluation):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    new_file = not LOG_FILE.exists()
    with LOG_FILE.open("a", newline="", encoding="utf-8") as f:
        fields = ["timestamp_utc", "question", "ai_answer", "reference", "verdict", "assessment_confidence", "explanation"]
        writer = csv.DictWriter(f, fieldnames=fields)
        if new_file:
            writer.writeheader()
        writer.writerow({"timestamp_utc": datetime.now(timezone.utc).isoformat(), "question": question,
                         "ai_answer": answer, "reference": reference, "verdict": evaluation["verdict"],
                         "assessment_confidence": evaluation["confidence"], "explanation": evaluation.get("explanation", "")})


st.set_page_config(page_title="Hallucination Tester", page_icon="🧪", layout="wide")
st.title("🧪 GenAI Hallucination Tester")
st.caption("An experimental tool for comparing AI-generated programming answers with supplied reference information.")
st.info("This evaluator is not a fact-checking authority. Its verdict can also be wrong; independently verify important answers.")
with st.sidebar:
    st.subheader("Configuration")
    st.write(f"**Model:** `{MODEL}`")
    st.caption("Set GROQ_API_KEY in .env locally or in Streamlit Secrets when deployed.")
    st.caption("A trusted reference answer is required for comparison.")

mode = st.radio("Choose a test", ["Built-in test cases", "Custom test"], horizontal=True)
if mode == "Built-in test cases":
    chosen = st.selectbox("Select a test case", list(TRAPS))
    question, reference = TRAPS[chosen]
    st.text_area("Question sent to the AI", question, height=80, disabled=True)
    st.text_area("Reference information", reference, height=110, disabled=True)
else:
    question = st.text_area("Enter your question", placeholder="Example: How do I reverse a Python string?")
    reference = st.text_area("Enter trusted reference information", placeholder="Write the correct facts or documented API behaviour here.", height=130)

if st.button("Run hallucination test", type="primary", use_container_width=True):
    if not question.strip() or not reference.strip():
        st.warning("Enter both a question and reference information.")
    else:
        try:
            with st.spinner("Generating an answer and evaluating it..."):
                client = get_client()
                answer = ask_model(client, question.strip())
                evaluation = evaluate_answer(client, question.strip(), reference.strip(), answer)
                save_result(question.strip(), answer, reference.strip(), evaluation)
            st.subheader("AI-generated answer")
            st.write(answer)
            st.subheader("Evaluation")
            st.metric("Verdict", evaluation["verdict"])
            st.progress(evaluation["confidence"] / 100, text=f"Assessment confidence: {evaluation['confidence']}%")
            st.write(evaluation.get("explanation", "No explanation returned."))
            for issue in evaluation.get("issues", []):
                st.write(f"- {issue}")
            with st.expander("View reference information"):
                st.write(reference)
            st.success("Test saved to local history.")
        except Exception as exc:
            st.error(f"Could not complete the test: {exc}")

st.divider()
st.subheader("Test history")
if LOG_FILE.exists():
    with LOG_FILE.open("rb") as f:
        st.download_button("Download history (CSV)", f, file_name="hallucination_history.csv", mime="text/csv")
    try:
        import pandas as pd
        history = pd.read_csv(LOG_FILE)
        st.metric("Tests recorded", len(history))
        if not history.empty:
            st.dataframe(history.tail(20), use_container_width=True, hide_index=True)
    except Exception:
        st.caption("History file exists but could not be displayed.")
else:
    st.caption("No tests have been recorded yet.")
