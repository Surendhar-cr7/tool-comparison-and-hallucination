# GenAI Hallucination Tester & Tool Comparison

A multi-page Streamlit application for testing LLM hallucinations on programming and API questions, and comparing Groq-hosted models, system prompts, and temperatures side by side.

## 🌐 Website Links

| Page | Description | Live Link |
| :--- | :--- | :--- |
| **Hallucination Tester** | Run built-in API traps or custom questions against a trusted reference and log results to CSV | [Open Hallucination Tester](https://tool-comparison-and-hallucination-cs6r7r7bgkb4rcxruzsptk.streamlit.app/) |
| **Tool & Prompt Comparison** | Compare two Groq models, system prompt presets, and temperatures side by side | [Open Tool Comparison](https://tool-comparison-and-hallucination-cs6r7r7bgkb4rcxruzsptk.streamlit.app/Tool_Comparison) |
| **Source Code** | Full project repository on GitHub | [View on GitHub](https://github.com/Surendhar-cr7/tool-comparison-and-hallucination) |

> **Limitation:** This is an experimental evaluation prototype, not a definitive fact-checking system. The evaluator is a separate LLM call and can also make mistakes. Always verify important technical claims against official documentation.

## 📝 Logs

- [Tool Comparison](tool-comparison.md)
- [Hallucination Log](hallucination-log.md)

## ✨ Features

- **Built-in & Custom Traps:** Seven preloaded programming/API misconception tests (`df.auto_fix_errors()`, `list.sum()`, `requests.get_json()`, `np.smart_round()`, `str.reverse()`, `os.path.copy()`, and `json.parse()`), plus custom question and reference inputs.
- **Structured Evaluation:** Compares the generated answer against supplied reference information and returns a verdict (`Likely hallucination`, `Seems consistent`, or `Needs human review`), assessment confidence (0–100), explanation, and flagged issues.
- **Side-by-Side Comparison (`pages/2_Tool_Comparison.py`):** Run two configurations (model, system prompt preset, temperature) on the same question and compare verdicts, confidence, latency, and token usage.
- **Rate-Limit Handling:** Supports separate Groq free-tier models (`openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`) and includes a 5-second delay between comparison runs to stay under 429 TPM limits.
- **History & Export:** Logs test runs to a local CSV file (`data/hallucination_log.csv`) with in-app download support.
- **Offline Unit Tests:** Mocked `pytest` suite covering JSON parsing, confidence clamping, fallback handling, and comparison flow without spending API tokens.

## 📁 Project Structure

```text
hallucination_tester/
├── app.py                        # Main Hallucination Tester page
├── pages/
│   └── 2_Tool_Comparison.py      # Side-by-side model & prompt comparison UI
├── modules/
│   └── tool_comparison.py        # Groq client, prompt presets, evaluator, and runner
├── tests/
│   ├── README.md
│   └── test_tool_comparison.py   # Offline pytest unit tests
├── data/
│   └── .gitkeep                  # Local CSV history is gitignored
├── .streamlit/
│   └── config.toml
├── tool-comparison.md            # Manual tool comparison notes
├── hallucination-log.md          # Manual hallucination tracking log
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 💻 Run Locally (Windows PowerShell)

```powershell
git clone https://github.com/Surendhar-cr7/tool-comparison-and-hallucination.git
cd tool-comparison-and-hallucination
python -m pip install -r requirements.txt pytest
Copy-Item .env.example .env
notepad .env
```

Add your Groq API key to `.env`:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-120b
```

Run the offline unit tests:

```powershell
python -m pytest -v
```

Start the app:

```powershell
python -m streamlit run app.py
```

## 🚀 Deployment (Streamlit Community Cloud)

1. Connect the GitHub repository (`Surendhar-cr7/tool-comparison-and-hallucination`), branch `main`, main file path `app.py`.
2. In **Settings → Secrets**, add:

```toml
GROQ_API_KEY = "your_groq_api_key_here"
GROQ_MODEL = "openai/gpt-oss-120b"
```

Both `app.py` and `pages/2_Tool_Comparison.py` load environment variables from `.env` locally and automatically fall back to `st.secrets` when deployed.

## ⚙️ How It Works

1. The user selects a built-in trap or enters a custom question and trusted reference.
2. The generation model produces an answer.
3. A second model call compares the answer against the reference and returns a structured JSON assessment.
4. On the **Tool Comparison** page, two configurations (models, prompt styles, temperatures) are evaluated back to back and displayed with latency and token usage.
5. Results on the main page are appended to `data/hallucination_log.csv` and can be downloaded from the UI.

## 🔮 Next Improvements

- Add retrieval from trusted documentation (RAG) instead of relying only on manually entered references.
- Include source citations and exact evidence spans.
- Evaluate against a labelled benchmark dataset to measure precision, recall, and F1-score.
- Use a persistent database for multi-user history on deployed instances.

Built by **Surendhar B** · [GitHub](https://github.com/Surendhar-cr7)
