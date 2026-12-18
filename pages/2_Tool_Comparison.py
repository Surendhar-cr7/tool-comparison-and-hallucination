import os
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import TRAPS
from modules.tool_comparison import (
    AVAILABLE_MODELS,
    DEFAULT_MODEL,
    PROMPT_PRESETS,
    compare_two_configs,
    get_client,
)

# Sync Streamlit Community Cloud secrets if present.
try:
    if "GROQ_API_KEY" not in os.environ and "GROQ_API_KEY" in st.secrets:
        os.environ["GROQ_API_KEY"] = st.secrets["GROQ_API_KEY"]
    if "GROQ_MODEL" not in os.environ and "GROQ_MODEL" in st.secrets:
        os.environ["GROQ_MODEL"] = st.secrets["GROQ_MODEL"]
except Exception:
    pass

st.set_page_config(page_title="Tool & Prompt Comparison", page_icon="⚖️", layout="wide")
st.title("⚖️ Side-by-Side Tool & Prompt Comparison")
st.caption(
    "Compare two Groq models, temperatures, or system prompts on the same hallucination trap."
)

mode = st.radio("Test input", ["Built-in test cases", "Custom test"], horizontal=True)
if mode == "Built-in test cases":
    chosen = st.selectbox("Select a test case", list(TRAPS))
    question, reference = TRAPS[chosen]
    st.text_area("Question", question, height=70, disabled=True)
    st.text_area("Reference", reference, height=90, disabled=True)
else:
    question = st.text_area("Enter your question", placeholder="e.g., How do I use requests.get_json()?")
    reference = st.text_area("Enter trusted reference information", height=100)

col_cfg_a, col_cfg_b = st.columns(2)
with col_cfg_a:
    st.subheader("Configuration A")
    model_a = st.selectbox("Model A", AVAILABLE_MODELS, index=0, key="model_a")
    preset_a = st.selectbox("Prompt style A", list(PROMPT_PRESETS), index=0, key="preset_a")
    temp_a = st.slider("Temperature A", 0.0, 1.0, 0.2, 0.1, key="temp_a")

with col_cfg_b:
    st.subheader("Configuration B")
    model_b = st.selectbox("Model B", AVAILABLE_MODELS, index=0, key="model_b")
    preset_b = st.selectbox("Prompt style B", list(PROMPT_PRESETS), index=1, key="preset_b")
    temp_b = st.slider("Temperature B", 0.0, 1.0, 0.0, 0.1, key="temp_b")

evaluator_model = st.sidebar.selectbox(
    "Evaluator model",
    AVAILABLE_MODELS,
    index=AVAILABLE_MODELS.index(DEFAULT_MODEL) if DEFAULT_MODEL in AVAILABLE_MODELS else 0,
)

if st.button("Compare A vs B", type="primary", use_container_width=True):
    if not question.strip() or not reference.strip():
        st.warning("Enter both a question and reference information.")
    else:
        try:
            client = get_client()
            with st.spinner("Running both configurations and evaluating..."):
                results = compare_two_configs(
                    client=client,
                    question=question.strip(),
                    reference=reference.strip(),
                    config_a={
                        "label": "Config A",
                        "model": model_a,
                        "system_prompt": PROMPT_PRESETS[preset_a],
                        "temperature": temp_a,
                    },
                    config_b={
                        "label": "Config B",
                        "model": model_b,
                        "system_prompt": PROMPT_PRESETS[preset_b],
                        "temperature": temp_b,
                    },
                    evaluator_model=evaluator_model,
                )

            summary = pd.DataFrame(
                [
                    {
                        "Config": r["label"],
                        "Model": r["model"],
                        "Temp": r["temperature"],
                        "Verdict": r["evaluation"]["verdict"],
                        "Confidence": f"{r['evaluation']['confidence']}%",
                        "Latency (s)": r["latency_s"],
                        "Tokens": r["total_tokens"],
                    }
                    for r in results
                ]
            )
            st.subheader("Summary")
            st.dataframe(summary, use_container_width=True, hide_index=True)

            out_a, out_b = st.columns(2)
            for col, r in zip((out_a, out_b), results):
                with col:
                    ev = r["evaluation"]
                    st.markdown(f"### {r['label']} — `{r['model']}`")
                    st.metric("Verdict", ev["verdict"], f"{ev['confidence']}% confidence")
                    st.write("**Answer:**")
                    st.write(r["answer"])
                    st.write(f"**Evaluator note:** {ev['explanation']}")
                    if ev["issues"]:
                        st.write("**Flagged issues:**")
                        for issue in ev["issues"]:
                            st.write(f"- {issue}")
        except Exception as exc:
            st.error(f"Comparison failed: {exc}")