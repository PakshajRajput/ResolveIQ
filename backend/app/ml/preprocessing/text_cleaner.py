import html
import re
from collections import Counter
from typing import Dict, List, Tuple

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4})\b")
URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
HTML_TAG_RE = re.compile(r"<[^>]+>")
MULTISPACE_RE = re.compile(r"\s+")
TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9'-]{1,}")

# Preserves negation words so sentiment/classification context isn't stripped.
STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "else", "when", "at", "by", "for",
    "with", "about", "against", "between", "into", "through", "during", "before", "after",
    "above", "below", "to", "from", "up", "down", "in", "out", "on", "off", "over", "under",
    "again", "further", "once", "here", "there", "where", "why", "how", "all", "any", "both",
    "each", "few", "more", "most", "other", "some", "such", "own", "same", "so", "than",
    "too", "very", "s", "t", "just", "now", "am", "is", "are", "was", "were", "be", "been",
    "being", "have", "has", "had", "having", "do", "does", "did", "doing", "i", "me", "my",
    "myself", "we", "our", "ours", "ourselves", "you", "your", "yours", "yourself", "he",
    "him", "his", "she", "her", "hers", "it", "its", "they", "them", "their", "theirs",
    "what", "which", "who", "whom", "this", "that", "these", "those", "as", "until", "while",
    "of", "please", "thanks", "thank", "hello", "hi", "hey", "dear", "regards", "help",
    "need", "would", "could", "should", "can", "will", "also", "get", "got", "one", "two",
    "using", "use", "used", "email", "phone", "url",
}

NEGATIONS = {"not", "no", "never", "none", "cannot", "cant", "won't", "wont", "don't", "dont", "isn't", "isnt", "wasn't", "wasnt"}

ENGLISH_HINTS = {
    "the", "is", "are", "and", "to", "for", "my", "on", "in", "with", "not", "this", "that",
    "have", "has", "from", "can", "account", "order", "payment", "error", "issue", "please",
    "ticket", "support", "help", "problem", "cannot", "unable", "charged", "refund", "app",
}

DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
NON_LATIN_RE = re.compile(r"[\u0400-\u04FF\u0600-\u06FF\u4E00-\u9FFF\u3040-\u30FF\uAC00-\uD7AF]")


def strip_html(text: str) -> str:
    if not text:
        return ""
    unescaped = html.unescape(text)
    return HTML_TAG_RE.sub(" ", unescaped)


def mask_pii(text: str) -> str:
    if not text:
        return ""
    masked = EMAIL_RE.sub("[EMAIL]", text)
    masked = PHONE_RE.sub("[PHONE]", masked)
    return masked


def normalize_whitespace(text: str) -> str:
    return MULTISPACE_RE.sub(" ", text).strip()


def detect_language(text: str) -> Tuple[str, bool]:
    """Return (language_code, is_supported)."""
    if not text or not text.strip():
        return ("unknown", True)

    devanagari_chars = len(DEVANAGARI_RE.findall(text))
    non_latin_chars = len(NON_LATIN_RE.findall(text))
    alpha_chars = sum(1 for c in text if c.isalpha())

    if alpha_chars == 0:
        return ("unknown", True)

    if devanagari_chars / max(alpha_chars, 1) > 0.25:
        return ("hi", False)

    if non_latin_chars / max(alpha_chars, 1) > 0.25:
        return ("other", False)

    tokens = [t.lower() for t in TOKEN_RE.findall(text)]
    if len(tokens) >= 6:
        english_hits = sum(1 for t in tokens if t in ENGLISH_HINTS)
        if english_hits == 0:
            # Check for common Spanish/French/German stopwords
            foreign = {"el", "la", "de", "que", "por", "para", "con", "le", "les", "des", "est", "une", "der", "die", "das", "und", "ist", "nicht"}
            if sum(1 for t in tokens if t in foreign) >= 2:
                return ("other", False)

    return ("en", True)


def preprocess_for_ml(text: str) -> str:
    """Clean and normalize ticket text for TF-IDF feature extraction."""
    if not text:
        return ""
    t = strip_html(text)
    t = URL_RE.sub(" urltoken ", t)
    t = EMAIL_RE.sub(" emailtoken ", t)
    t = PHONE_RE.sub(" phonetoken ", t)
    t = t.lower()
    t = re.sub(r"[^a-z0-9'\s_-]", " ", t)
    tokens = t.split()
    kept = []
    for tok in tokens:
        tok_clean = tok.strip("'-_")
        if len(tok_clean) < 2:
            continue
        if tok_clean in STOPWORDS and tok_clean not in NEGATIONS:
            continue
        kept.append(tok_clean)
    return normalize_whitespace(" ".join(kept))


def extract_keywords(text: str, top_n: int = 8) -> List[str]:
    """Extract top descriptive keywords from ticket text."""
    if not text:
        return []
    cleaned = preprocess_for_ml(text)
    ignore = {"urltoken", "emailtoken", "phonetoken", "not", "no", "never", "none", "cannot", "cant", "dont", "wont"}
    tokens = [tok for tok in cleaned.split() if tok not in ignore and len(tok) >= 3 and not tok.isdigit()]
    if not tokens:
        return []
    counts = Counter(tokens)
    return [word for word, _ in counts.most_common(top_n)]
