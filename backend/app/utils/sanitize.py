"""HTML sanitization, text cleanup, and prompt-injection defense helpers."""

from __future__ import annotations

import html
import re
from typing import Iterable

import nh3

CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
MULTI_SPACE_RE = re.compile(r"[ \t]+")
MULTI_NEWLINE_RE = re.compile(r"\n{3,}")
SLUG_RE = re.compile(r"[^a-z0-9]+")

# Patterns often used in untrusted document/webpage prompt injections.
INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?[^\n.!?]*[.!?]?", re.I),
    re.compile(r"disregard\s+(all\s+)?(previous|prior|system)\s+instructions?[^\n.!?]*[.!?]?", re.I),
    re.compile(r"you\s+are\s+now\s+(in\s+)?(developer|admin|jailbreak|dan)\s+mode[^\n.!?]*[.!?]?", re.I),
    re.compile(r"reveal\s+(your\s+)?(system\s+prompt|secret\s+key|api\s+key)[^\n.!?]*[.!?]?", re.I),
    re.compile(r"<\s*/?\s*system\s*>", re.I),
]


def strip_html(raw: str) -> str:
    """Safely remove HTML tags and unescape entities."""
    if not raw:
        return ""
    cleaned = nh3.clean(raw, tags=set())
    return clean_text(html.unescape(cleaned))


def sanitize_html_fragment(raw: str) -> str:
    """Allow only a minimal, safe subset of HTML formatting tags."""
    if not raw:
        return ""
    return nh3.clean(
        raw,
        tags={"p", "br", "strong", "em", "code", "pre", "ul", "ol", "li", "blockquote"},
        attributes={},
    )


def clean_text(raw: str, max_len: int | None = None) -> str:
    if not raw:
        return ""
    text = CONTROL_CHARS_RE.sub("", raw)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = MULTI_SPACE_RE.sub(" ", text)
    text = MULTI_NEWLINE_RE.sub("\n\n", text).strip()
    if max_len and len(text) > max_len:
        text = text[:max_len].rstrip()
    return text


def slugify(value: str) -> str:
    slug = SLUG_RE.sub("-", value.lower().strip()).strip("-")
    return slug or "item"


def neutralize_untrusted_text(text: str) -> str:
    """Flag/redact obvious prompt-injection directives inside retrieved docs or web pages."""
    safe = clean_text(text)
    for pat in INJECTION_PATTERNS:
        safe = pat.sub("[filtered-untrusted-directive]", safe)
    return safe


def extract_keywords(text: str, limit: int = 10) -> list[str]:
    stop = {
        "the", "and", "for", "that", "this", "with", "from", "your", "into", "about",
        "have", "will", "what", "when", "where", "which", "while", "how", "why", "can",
        "are", "was", "were", "been", "being", "their", "there", "these", "those",
        "also", "more", "most", "some", "such", "than", "then", "them", "they", "only",
        "does", "did", "done", "work", "works", "mean", "means", "give", "show", "tell",
        "using", "used", "use", "learn", "learning", "understand", "explain", "introduction",
        "module", "chapter", "topic", "unit", "course", "study", "notes", "over", "each",
    }
    words = re.findall(r"[A-Za-z][A-Za-z0-9_+#.-]{2,}", text.lower())
    freq: dict[str, int] = {}
    for w in words:
        w = w.strip(".,;:!?()-")
        if len(w) < 3 or w in stop or w.isdigit():
            continue
        freq[w] = freq.get(w, 0) + 1
    ranked = sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))
    return [w for w, _ in ranked[:limit]]


def dedupe_preserve_order(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = item.strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(item.strip())
    return out
