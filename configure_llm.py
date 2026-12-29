"""Enter a replacement Groq key locally without echoing or writing it to source."""
import argparse
import getpass
import sys

from dealqa.credentials import DEFAULT_GROQ_MODEL, SUPPORTED_GROQ_MODELS, save_groq_key, remove_groq_key


def main():
    parser = argparse.ArgumentParser(description="Configure Groq using Windows Credential Manager")
    parser.add_argument("--model", default=DEFAULT_GROQ_MODEL, choices=sorted(SUPPORTED_GROQ_MODELS))
    parser.add_argument("--remove", action="store_true", help="Remove the saved Groq credential")
    args = parser.parse_args()
    if args.remove:
        remove_groq_key()
        print("Saved Groq credential removed. An environment key, if set, remains under your control.")
        return 0
    if not sys.stdin.isatty():
        print("Run this command in your own terminal. The API key is entered through a hidden prompt.", file=sys.stderr)
        return 1
    print("Groq setup — enter a NEW key after revoking any key shared in chat.")
    print("The key is hidden while typing and saved in Windows Credential Manager.")
    key = getpass.getpass("Replacement Groq API key: ").strip()
    if not key or any(c.isspace() for c in key):
        print("The key was empty or contained whitespace. Nothing was saved.", file=sys.stderr)
        return 1
    try:
        from openai import OpenAI
        client = OpenAI(api_key=key, base_url="https://api.groq.com/openai/v1", timeout=20, max_retries=0)
        models = {model.id for model in client.models.list().data}
        if args.model not in models:
            print("That model is not available on this account. Choose another supported model. Nothing was saved.", file=sys.stderr)
            return 1
        save_groq_key(key, args.model)
    except Exception as exc:
        status = getattr(exc, "status_code", None)
        reason = "Authentication failed" if status in {401,403} else "Could not verify the connection or save the credential"
        # Provider exceptions can include request data. Never echo them.
        print(f"{reason}. Check the key, connection and Windows account, then retry. Nothing was printed or logged from the credential.", file=sys.stderr)
        return 1
    finally:
        key = None
    print(f"Groq connection verified. Model: {args.model}")
    print("Refresh http://127.0.0.1:8000 and choose 'Groq generation' below the question box.")
    print("The setup check lists models; it does not send deal documents or generate an answer.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
