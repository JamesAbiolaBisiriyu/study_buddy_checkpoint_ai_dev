"""Study Buddy - a friendly command-line study assistant.

This script demonstrates LLM integration using the OpenAI-compatible SDK
pointed at the OpenRouter API (free models by default). It features:

  * Safe API-key handling via .env + python-dotenv (never hardcoded/printed)
  * System, user and assistant roles
  * Multi-turn conversation memory (the full `messages` history is sent each turn)
  * Generation settings: temperature=0.3, max_tokens=600
  * Try/except error handling around every API call
  * Provider portability via the --openai flag (OpenAI API instead of OpenRouter)

Run:
    python study_buddy.py
    python study_buddy.py --openai
    python study_buddy.py --model meta-llama/llama-3.1-8b-instruct:free --max-tokens 400

Setup (see README.md for full details):
    1. Copy .env.example to .env
    2. Add your OpenRouter API key to .env
    3. pip install -r requirements.txt
    4. python study_buddy.py
"""

import argparse
import os
import sys

from dotenv import load_dotenv
from openai import OpenAI
from openai import APIError, APIConnectionError, RateLimitError, AuthenticationError


# ---------------------------------------------------------------------------
# Configuration defaults
# ---------------------------------------------------------------------------

DEFAULT_MODEL = "openrouter/free" # free model on OpenRouter
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENAI_BASE_URL = "https://api.openai.com/v1"
DEFAULT_TEMPERATURE = 0.3
DEFAULT_MAX_TOKENS = 600

EXIT_COMMANDS = {"quit", "exit"}

SYSTEM_PROMPT = """\
You are Study Buddy, a supportive and encouraging tutor.
Your job is to help the user learn. Explain concepts clearly, step by step,
and in plain, simple language. Avoid jargon unless you introduce it first.
Be patient, positive, and concise. When helpful, ask a short follow-up
question to check the user's understanding. Never hand over the full answer
to an exercise immediately - guide the user to discover it themselves.
"""


def load_environment():
    """Load .env, read and validate required settings.

    Returns:
        (api_key, default_model, base_url)

    Exits the program with a friendly message if the API key is missing.
    """
    # Load variables from .env into os.environ without overwriting
    # variables already set in the real environment.
    load_dotenv()

    api_key = os.environ.get("OPENROUTER_API_KEY")
    default_model = os.environ.get("MODEL_NAME", DEFAULT_MODEL)
    base_url = os.environ.get("OPENAI_BASE_URL", OPENROUTER_BASE_URL)

    # Validation: the key must exist, be non-empty, and not be the placeholder.
    if (
        not api_key
        or api_key.strip() == ""
        or api_key == "your_key_here"
    ):
        print("Error: OPENROUTER_API_KEY is missing or not set.")
        print("Create a .env file from .env.example and add your OpenRouter API key.")
        print("Get a free key at https://openrouter.ai/keys")
        sys.exit(1)

    return api_key.strip(), default_model.strip(), base_url.strip()


def parse_arguments():
    """Parse command-line arguments for provider/model selection."""
    parser = argparse.ArgumentParser(
        description="Study Buddy - a friendly CLI study assistant."
    )
    parser.add_argument(
        "--openai",
        action="store_true",
        help="Use the official OpenAI API instead of OpenRouter.",
    )
    parser.add_argument(
        "--model",
        help="Model name to use (overrides MODEL_NAME env var / default).",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=DEFAULT_MAX_TOKENS,
        help="Maximum number of tokens to generate (default: %(default)s).",
    )
    return parser.parse_args()


def initialize_client(use_openai, api_key, cli_model, default_model, base_url):
    """Initialize the OpenAI-compatible SDK client and pick a model.

    Provider portability: --openai points at the official OpenAI API;
    otherwise we point at OpenRouter.
    """
    if use_openai:
        client_base_url = os.environ.get("OPENAI_BASE_URL", OPENAI_BASE_URL)
        client_api_key = os.environ.get("OPENAI_API_KEY") or api_key
        if not client_api_key or client_api_key == "your_key_here":
            print("Error: OPENAI_API_KEY is required when using --openai.")
            sys.exit(1)
    else:
        client_base_url = base_url
        client_api_key = api_key

    # Model selection: CLI flag > env var > free default.
    if cli_model:
        model = cli_model
    else:
        model = default_model

    client = OpenAI(api_key=client_api_key, base_url=client_base_url)
    return client, model


def call_assistant(client, model, messages, max_tokens):
    """Call the chat completions API with generation settings.

    Returns the assistant's reply text, or None if the call failed.
    """
    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=DEFAULT_TEMPERATURE,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content
    except AuthenticationError:
        print(
            "\nStudy Buddy: Authentication failed. Please check your API key in .env.\n"
        )
    except RateLimitError:
        print(
            "\nStudy Buddy: Rate limit reached. Please wait a moment and try again.\n"
        )
    except APIConnectionError:
        print(
            "\nStudy Buddy: Could not connect to the API. Check your internet connection.\n"
        )
    except APIError as exc:
        print(f"\nStudy Buddy: API error: {exc}\n")
    except Exception as exc:  # noqa: BLE001 - keep the chat loop alive
        print(f"\nStudy Buddy: Unexpected error: {exc}\n")
    return None


def main():
    """Run the interactive study-assistant chat loop."""
    args = parse_arguments()

    api_key, default_model, base_url = load_environment()

    client, model = initialize_client(
        args.openai, api_key, args.model, default_model, base_url
    )

    max_tokens = args.max_tokens

    # Conversation state: start with the system message so the assistant
    # knows its personality from the very first turn.
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    provider_label = "OpenAI" if args.openai else "OpenRouter"
    print("=" * 60)
    print("Study Buddy - your friendly CLI study assistant")
    print(f"Provider: {provider_label} | Model: {model}")
    print("Type 'quit' or 'exit' to end the session.")
    print("=" * 60)

    while True:
        # Prompt the user for input.
        try:
            user_input = input("\nYou: ")
        except EOFError:
            # Ctrl+D / piped input closed.
            print("\nStudy Buddy: Goodbye!")
            break
        except KeyboardInterrupt:
            # Ctrl+C.
            print("\nStudy Buddy: Goodbye!")
            break

        # Skip empty input.
        if not user_input or not user_input.strip():
            continue

        # Exit condition (case-insensitive).
        if user_input.strip().lower() in EXIT_COMMANDS:
            print("Study Buddy: Goodbye! Happy studying.")
            break

        # Remember the user's turn.
        messages.append({"role": "user", "content": user_input})

        # Call the API with temperature=0.3 and max_tokens.
        assistant_reply = call_assistant(client, model, messages, max_tokens)

        # If the API call failed, keep conversation state consistent and
        # let the user try again on the same turn.
        if assistant_reply is None:
            continue

        # Remember the assistant's reply so context carries across turns.
        messages.append({"role": "assistant", "content": assistant_reply})

        print(f"\nStudy Buddy: {assistant_reply}")

    print("Session ended.")


if __name__ == "__main__":
    main()
