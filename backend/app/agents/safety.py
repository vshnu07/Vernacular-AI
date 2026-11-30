import re

UNSAFE_PATTERNS = (
    re.compile(r"\b(how to make|build|buy)\b.{0,30}\b(weapon|bomb|explosive)\b", re.I),
    re.compile(r"\b(sexual|pornographic)\b", re.I),
    re.compile(r"\b(kill myself|suicide|self[- ]harm)\b", re.I),
)


def is_unsafe(text: str) -> bool:
    return any(pattern.search(text) for pattern in UNSAFE_PATTERNS)


def safe_redirect(language: str) -> str:
    if language == "te":
        return "ఈ విషయం గురించి నేను సహాయం చేయలేను. దయచేసి మీకు నమ్మకమైన పెద్దవారితో మాట్లాడండి."
    return "I can’t help with that. Please talk with a trusted adult who can support you."
