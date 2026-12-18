# Tool Comparison

| Tool | Accuracy (1-5) | Clarity (1-5) | Admitted uncertainty? (Y/N) | Notes |
| :--- | :--- | :--- | :--- | :--- |
| ChatGPT | 4 | 5 | Y | Caught most non-existent methods (`list.sum()`, `requests.get_json()`) and clearly explained the real alternatives. |
| Gemini | 4 | 4 | Y | Correctly flagged `df.auto_fix_errors()` as non-existent and suggested `dropna()` / `fillna()`. |
| Claude | 5 | 5 | Y | Directly stated uncertainty and pointed out fake APIs without inventing parameters. |
| Copilot | 3 | 4 | N | Occasionally completed code using assumed methods before correcting itself. |
