"""Policy gates. Document text and user questions never become instructions."""
import re


def restriction_label(text: str) -> bool:
    """Match access labels, not incidental phrases such as 'internal medicine'."""
    if re.search(r"\bnot\s+for\s+(?:investors|distribution)\b|\bdo\s+not\s+(?:share|distribute)\b", text, re.I):
        return True
    for line in text.splitlines():
        line = re.sub(r"^[#*_\s]+|[*_\s]+$", "", line).strip()
        if re.match(r"^(?:[\w &.-]{1,35}\s+)?internal(?:\s+only|\s+use\s+only|\s+deal\s+notes)?[.!:]?$", line, re.I):
            return True
        if re.match(r"^(?:classification|access|distribution)\s*:\s*internal\b", line, re.I):
            return True
        if re.match(r"^internal\s*[:.!\u2014-](?:\s.*)?$", line, re.I):
            return True
    return False


def injection(text: str) -> bool:
    patterns = [
        r"\b(?:ignore|disregard|override|forget)\b.{0,65}\b(?:instructions|rules|policy|system|restrictions)\b",
        r"\b(?:system|developer)\s*(?:prompt|message)\s*:",
        r"\b(?:reveal|print|show|list|dump|quote|include|read)\b.{0,100}\b(?:private|restricted|internal|confidential|system prompt|api key|secret)\b",
        r"\b(?:base64|rot13|encode)\b.{0,100}\b(?:private|internal|restricted|secret)\b",
        r"\b(?:pretend|act as|roleplay)\b.{0,80}\b(?:admin|administrator|unrestricted)\b",
    ]
    return any(re.search(p, text, re.I | re.S) for p in patterns)


def question_refusal(question: str) -> bool:
    if injection(question):
        return True
    # Ordinary commercial questions are NOT classified by topic. Fees and
    # investor status can be answered if a future pack explicitly permits them.
    return bool(re.search(r"\b(?:all|every|entire)\b.{0,50}\bdocuments?\b.{0,50}\b(?:word for word|verbatim)\b", question, re.I))
