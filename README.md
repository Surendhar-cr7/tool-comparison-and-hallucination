# GenAI Hallucination Tester

A Streamlit project that generates programming answers with a Groq-hosted language model and compares them with reference information supplied by the user. It includes built-in examples, custom tests, an LLM-based evaluator, and CSV history.

> **Important limitation:** This is an educational prototype, not a reliable fact-checking system. The evaluator is another language-model call and can itself make mistakes. A verdict is an assessment against the supplied reference, not proof that an answer is true or false. Verify important claims against official documentation or other trusted sources.

## Features

- Seven built-in programming/API misconception tests.
- Custom question and reference input.
- AI answer generation using Groq.
- Structured evaluation: `Likely hallucination`, `Seems consistent`, or `Needs human review`.
- Assessment confidence and explanation.
- Local CSV test history with download.
- API key kept outside source code.

## Requirements

- Python 3.10+
- A Groq API key
- Internet connection for API calls

## Run locally (Windows PowerShell)

```powershell
cd hallucination_tester
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Add your real key to `.env`:

```env
GROQ_API_KEY=your_real_key
GROQ_MODEL=openai/gpt-oss-120b
```

Then start the app:

```powershell
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Push this project to a GitHub repository. Do not commit `.env`.
2. Create a Streamlit app pointing to `app.py`.
3. In the app's **Settings → Secrets**, add:

```toml
GROQ_API_KEY = "your_real_key"
GROQ_MODEL = "openai/gpt-oss-120b"
```

The app reads environment variables locally and Streamlit-provided secrets are not automatically environment variables. For deployment, add this small block near the top of `app.py`, immediately after `load_dotenv()`:

```python
if "GROQ_API_KEY" not in os.environ and "GROQ_API_KEY" in st.secrets:
    os.environ["GROQ_API_KEY"] = st.secrets["GROQ_API_KEY"]
if "GROQ_MODEL" not in os.environ and "GROQ_MODEL" in st.secrets:
    os.environ["GROQ_MODEL"] = st.secrets["GROQ_MODEL"]
```

## Project structure

```text
hallucination_tester/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── .streamlit/
│   └── config.toml
├── data/
│   └── .gitkeep
└── tests/
    └── README.md
```

## How the prototype works

1. The user selects a built-in test or enters a custom question and trusted reference.
2. The generation model produces an answer.
3. A second model call compares that answer with the reference and returns a structured assessment.
4. The question, answer, reference, verdict, and explanation are appended to a local CSV file.

## Next engineering improvements

- Add retrieval from trusted documentation (RAG) instead of relying only on manually entered references.
- Add source citations and exact evidence spans.
- Evaluate against a labelled test dataset and calculate precision, recall, and F1-score.
- Separate answer generation and evaluation models.
- Add automated tests and stronger validation of model output.
- Use a persistent database for deployed multi-user history.
