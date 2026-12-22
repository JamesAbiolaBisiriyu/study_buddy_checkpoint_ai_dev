# Study Buddy - CLI Study Assistant

A friendly, memory-aware command-line study assistant that demonstrates
safe LLM integration using the **OpenAI-compatible SDK pointed at OpenRouter**
(free models by default) instead of a paid provider.

## Core skills demonstrated

- **Safe API-key handling** - `OPENROUTER_API_KEY` is loaded from `.env` via
  `python-dotenv`; the key is never hardcoded and never printed.
- **SDK usage** - the `openai` Python SDK calls `chat.completions.create`.
- **Messages & roles** - system / user / assistant messages are tracked.
- **Conversation memory** - the full `messages` history is sent on every turn,
  so the assistant remembers earlier context across a multi-turn chat.
- **Generation settings** - `temperature=0.3`, `max_tokens=600`.
- **Error handling** - every API call is wrapped in `try/except` with friendly
  messages; the program never crashes and conversation state stays consistent.
- **Provider portability** - the `--openai` flag switches to the official
  OpenAI API (`https://api.openai.com/v1`) using the same SDK.

## Files

| File | Purpose |
|------|---------|
| `study_buddy.py` | The CLI study assistant |
| `requirements.txt` | Python dependencies (`openai`, `python-dotenv`) |
| `.env.example` | Template for your environment variables (copy to `.env`) |
| `.gitignore` | Ignores `.env`, `__pycache__/`, `*.pyc`, `.venv/`, etc. |
| `PSEUDOCODE.md` | Detailed step-by-step pseudocode for the implementation |
| `transcript.txt` | Sample multi-turn terminal transcript |

## Prerequisites

- Python 3.10+ (tested with Python 3.15)
- A free OpenRouter API key

## 1. Get a free OpenRouter API key

1. Go to https://openrouter.ai/ and sign in (free).
2. Visit https://openrouter.ai/keys and create a new API key.
3. Copy the key (it starts with `sk-or-v1-...`).

OpenRouter offers several **free** models (marked with `:free`), so you can
run this assistant without paying.

## 2. Install dependencies

```bash
pip install -r requirements.txt
```

This installs `openai` and `python-dotenv`.

## 3. Create `.env` from `.env.example`

```bash
# (macOS / Linux)
cp .env.example .env

# (Windows PowerShell)
Copy-Item .env.example .env
```

Then open `.env` and paste your OpenRouter API key:

```
OPENROUTER_API_KEY=sk-or-v1-your_actual_key_here
MODEL_NAME=meta-llama/llama-3.1-8b-instruct:free
OPENAI_BASE_URL=https://openrouter.ai/api/v1
```

> **Important:** `.env` contains a secret. It is already listed in
> `.gitignore` and **must never be committed to version control**.
> Only `.env.example` (with a placeholder) is safe to share.

## 4. Run the assistant

```bash
python study_buddy.py
```

Example session:

```text
You: What is photosynthesis?
Study Buddy: Photosynthesis is ...
You: How does it relate to plant growth?
Study Buddy: Because ...
quit
Study Buddy: Goodbye! Happy studying.
```

Use a different free model:

```bash
python study_buddy.py --model google/gemma-2-9b-it:free --max-tokens 400
```

Switch to the official OpenAI API (provider portability):

```bash
python study_buddy.py --openai
```

When using `--openai`, set `OPENAI_API_KEY` in your environment or `.env`
(the OpenAI base URL defaults to `https://api.openai.com/v1`).

## 5. Capture your own live transcript (optional)

To save a real run of the assistant to a file:

```bash
# macOS / Linux
python study_buddy.py | tee transcript_live.txt

# Windows PowerShell
python study_buddy.py | Tee-Object -FilePath transcript_live.txt
```

## Security reminder

- Never put a real API key in `.env.example` or commit it anywhere.
- Never print `OPENROUTER_API_KEY` to the terminal.
- Add `.env` to `.gitignore` (already done) before your first commit.
