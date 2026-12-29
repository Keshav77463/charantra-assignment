"""Local provider configuration. Secrets stay in the OS credential store."""
from __future__ import annotations

import hashlib
import json
import os
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "storage/llm_config.json"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
SUPPORTED_GROQ_MODELS = {"openai/gpt-oss-120b", "openai/gpt-oss-20b"}


def credential_target() -> str:
    project = hashlib.sha256(str(ROOT).encode("utf8")).hexdigest()[:16]
    return f"CharantraDealQA/{project}/groq"


def groq_settings() -> dict:
    try:
        saved = json.loads(CONFIG_PATH.read_text(encoding="utf8"))
    except (OSError, ValueError):
        saved = {}
    return {
        "model": saved.get("model") or os.environ.get("GROQ_MODEL") or DEFAULT_GROQ_MODEL,
        # Conservative configurable estimates, not a billing-price promise.
        "input_rate": float(os.environ.get("GROQ_INPUT_USD_PER_MILLION", saved.get("input_rate", 1))),
        "output_rate": float(os.environ.get("GROQ_OUTPUT_USD_PER_MILLION", saved.get("output_rate", 2))),
        "revision": saved.get("revision", "environment"),
    }


def _stored_groq_key() -> str | None:
    if os.name != "nt":
        return None
    try:
        import win32cred
        entry = win32cred.CredRead(credential_target(), win32cred.CRED_TYPE_GENERIC)
        value = entry["CredentialBlob"]
        return value.decode("utf8") if isinstance(value, bytes) else value
    except Exception:
        return None


def groq_key() -> str | None:
    # A replacement saved by the setup helper must take precedence over an
    # older environment inherited by a running server process.
    return _stored_groq_key() or os.environ.get("GROQ_API_KEY") or None


def groq_available() -> bool:
    return bool(groq_key())


def save_groq_key(key: str, model: str = DEFAULT_GROQ_MODEL):
    if os.name != "nt":
        raise RuntimeError("This setup saves keys using Windows Credential Manager. On another OS, set GROQ_API_KEY in your environment.")
    if model not in SUPPORTED_GROQ_MODELS:
        raise ValueError("Select one of the supported Groq structured-output models")
    import win32cred
    win32cred.CredWrite({"Type": win32cred.CRED_TYPE_GENERIC,
        "TargetName": credential_target(), "UserName": "groq",
        "CredentialBlob": key.encode("utf8"),
        "Persist": win32cred.CRED_PERSIST_LOCAL_MACHINE}, 0)
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary = CONFIG_PATH.with_suffix(".tmp")
    temporary.write_text(json.dumps({"provider":"groq", "model":model,
        "input_rate":1, "output_rate":2, "revision":uuid.uuid4().hex}, indent=2), encoding="utf8")
    temporary.replace(CONFIG_PATH)


def remove_groq_key():
    if os.name == "nt":
        import win32cred
        try:
            win32cred.CredDelete(credential_target(), win32cred.CRED_TYPE_GENERIC)
        except Exception as exc:
            if getattr(exc, "winerror", None) != 1168:
                raise
    CONFIG_PATH.unlink(missing_ok=True)
