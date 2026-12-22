# Study Buddy — Detailed Pseudocode

This document describes, step by step, how `study_buddy.py` works. It is
language-agnostic pseudocode written to be implemented directly in Python
using the OpenAI-compatible SDK pointed at OpenRouter.

---

## 1. Environment loading & validation

```
FUNCTION load_environment():
    # Load variables from .env file into os.environ (without overwriting
    # variables already set in the real environment).
    dotenv.load_dotenv()

    # Read the OpenRouter API key. Never hardcode it, never print it.
    api_key = os.environ.get("OPENROUTER_API_KEY")

    # Optional model override from the environment (e.g. MODEL_NAME=...).
    default_model = os.environ.get("MODEL_NAME", "openrouter/free")

    # Optional base URL override (defaults to OpenRouter).
    base_url = os.environ.get("OPENAI_BASE_URL", "https://openrouter.ai/api/v1")

    IF api_key is None OR api_key is empty OR api_key == "your_key_here":
        PRINT friendly error message:
            "Error: OPENROUTER_API_KEY is missing or not set."
            "Create a .env file from .env.example and add your OpenRouter key."
        EXIT program with a non-zero status code

    RETURN api_key, default_model, base_url
```

## 2. CLI argument parsing

```
FUNCTION parse_arguments():
    CREATE argument parser with description "Study Buddy - CLI study assistant"
    ADD flag --openai:
        help "Use the official OpenAI API instead of OpenRouter"
        action "store_true" (default False)
    ADD option --model:
        help "Model name to use (overrides MODEL_NAME env var / default)"
    ADD option --max-tokens:
        type integer, default 600
        help "Maximum number of tokens to generate"
    RETURN parsed arguments
```

## 3. Client initialization

```
FUNCTION initialize_client(use_openai, api_key, model, base_url):
    IF use_openai is True:
        # Provider portability: point at the official OpenAI API.
        client_base_url = "https://api.openai.com/v1"
        # Expect OPENAI_API_KEY in the environment for this path.
        client_api_key = os.environ.get("OPENAI_API_KEY", api_key)
    ELSE:
        client_base_url = base_url  # https://openrouter.ai/api/v1
        client_api_key = api_key

    # Instantiate the OpenAI-compatible SDK client.
    client = OpenAI(api_key=client_api_key, base_url=client_base_url)

    RETURN client, effective_model
```

Model selection rules:
- If `--model` CLI flag was provided, use it.
- Else if `MODEL_NAME` env var is set, use it.
- Else use the free default (`openrouter/free` for OpenRouter; a
  reasonable free/cheap chat model for OpenAI).

## 4. System prompt definition

```
SYSTEM_PROMPT = """
You are Study Buddy, a supportive and encouraging tutor.
Your job is to help the user learn. Explain concepts simply, step by step,
and in plain language. Avoid jargon unless you introduce it first.
Be patient, positive, and concise. Ask follow-up questions only when they
help the user check their understanding. Never give away the full answer
to an exercise immediately—guide the user to discover it themselves.
"""
```

## 5. Conversation state initialization

```
messages = [{"role": "system", "content": SYSTEM_PROMPT}]
```

The `messages` list holds the full multi-turn conversation history and is
passed to the API on every turn so the assistant remembers earlier context.

## 6. Main chat loop

```
FUNCTION main():
    api_key, default_model, base_url = load_environment()
    args = parse_arguments()
    client, model = initialize_client(args.openai, api_key, args.model,
                                      default_model, base_url)
    max_tokens = args.max_tokens
    temperature = 0.3
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    PRINT welcome message (mentions model being used and how to quit)

    LOOP forever:
        TRY:
            user_input = INPUT prompt "You: "
        EXCEPT EOFError:          # e.g. Ctrl+D / piped input closed
            PRINT newline + "Goodbye!"
            BREAK
        EXCEPT KeyboardInterrupt: # e.g. Ctrl+C
            PRINT newline + "Goodbye!"
            BREAK

        IF user_input is None OR stripped user_input is empty:
            CONTINUE  # skip empty input, reprompt

        IF stripped user_input lowercased in ("quit", "exit"):
            PRINT "Study Buddy: Goodbye! Happy studying."
            BREAK

        # 6a. Append user turn to conversation memory
        APPEND {"role": "user", "content": user_input} to messages

        # 6b. Call the API with generation settings
        TRY:
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=0.3,
                max_tokens=max_tokens,
            )
            assistant_reply = response.choices[0].message.content
        EXCEPT any API / network / authentication error AS err:
            PRINT friendly error message:
                "Sorry, I couldn't reach the study assistant right now."
                "Please check your API key and internet connection."
            # Do NOT append a fake assistant reply; conversation state stays
            # consistent because the user message is still in `messages`,
            # but we retry on the same turn instead of corrupting memory.
            CONTINUE

        # 6c. Append assistant reply to conversation memory
        APPEND {"role": "assistant", "content": assistant_reply} to messages

        # 6d. Print reply to terminal
        PRINT "Study Buddy: " + assistant_reply

    # End of loop
    PRINT "Session ended."

FUNCTION entry_point():
    IF this module is run as the main script:
        CALL main()
```

## 7. Exit / cleanup behavior

- On `quit` / `exit`: print a friendly goodbye and exit cleanly (code 0).
- On `EOFError` / `KeyboardInterrupt`: print "Goodbye!" and exit cleanly.
- On missing API key: exit with a non-zero status code before starting.
- On API error mid-conversation: print a friendly message, keep `messages`
  consistent, and let the user try again — the program never crashes.
- No API key or secret is ever written to disk or printed to the terminal.

---

## Mapping to the deliverables

| Step | Where it lives in `study_buddy.py` |
|------|------------------------------------|
| 1. Env loading & validation | `load_environment()` + `python-dotenv` |
| 2. CLI parsing | `argparse` with `--openai`, `--model`, `--max-tokens` |
| 3. Client init | `OpenAI(...)` with OpenRouter `base_url` |
| 4. System prompt | `SYSTEM_PROMPT` constant |
| 5. Conversation state | `messages` list seeded with system message |
| 6. Main chat loop | `while True` loop in `main()` |
| 7. Exit/cleanup | `break` paths + friendly messages + non-zero exit on missing key |
