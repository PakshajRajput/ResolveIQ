import re
from typing import Dict, List

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4})\b")
ORDER_ID_RE = re.compile(r"\b(?:ORD|ORDER|INV|TXN|TICKET|TKT|SUB|REF)[-#\s]?[A-Z0-9]{4,14}\b", re.IGNORECASE)
DATE_RE = re.compile(
    r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4}|"
    r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}(?:,?\s+\d{4})?)\b",
    re.IGNORECASE,
)
MONEY_RE = re.compile(r"(?:\$|€|£|USD\s?|INR\s?|EUR\s?)\d+(?:,\d{3})*(?:\.\d{2})?")
PRODUCT_RE = re.compile(
    r"\b(?:ResolveIQ\s+(?:Pro|Enterprise|Starter|API|Mobile|Cloud)|"
    r"Enterprise Plan|Pro Plan|Starter Plan|Free Plan|Business Plan|"
    r"iOS App|Android App|Mobile App|Web Dashboard|Desktop App|"
    r"SSO|SAML|OAuth|2FA|API v\d+|Webhook(?:s)?|Dashboard|Billing Portal|"
    r"Checkout|Payment Gateway|Export Tool|CSV Importer)\b",
    re.IGNORECASE,
)
ORG_RE = re.compile(
    r"\b(?:[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Inc\.|LLC|Ltd\.|Corp\.|Corporation|Technologies|Systems|Labs|Solutions|Group|Co\.|Bank)|"
    r"Stripe|PayPal|Razorpay|AWS|Azure|GCP|Okta|Slack|Jira|Salesforce|Shopify|FedEx|UPS|DHL)\b"
)
PERSON_RE = re.compile(
    r"(?:(?:Hi|Hello|Dear|From|Contact|Ask|Manager|Agent|Customer|Name)[:\s]+)([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b"
)
LOCATION_RE = re.compile(
    r"\b(?:New York|San Francisco|London|Berlin|Tokyo|Mumbai|Bengaluru|Bangalore|Delhi|Sydney|Toronto|Singapore|Chicago|Austin|Seattle|Boston|Dublin|Paris|India|United States|USA|UK|Canada|Germany|Australia)\b"
)


def extract_entities(text: str, mask_pii: bool = False) -> List[Dict]:
    """Extract structured entities with character offsets for UI highlighting."""
    if not text:
        return []

    patterns = [
        ("EMAIL", EMAIL_RE, True),
        ("PHONE", PHONE_RE, True),
        ("IDENTIFIER", ORDER_ID_RE, False),
        ("DATE", DATE_RE, False),
        ("AMOUNT", MONEY_RE, False),
        ("PRODUCT", PRODUCT_RE, False),
        ("ORGANIZATION", ORG_RE, False),
        ("LOCATION", LOCATION_RE, False),
    ]

    spans = []
    for label, regex, is_pii in patterns:
        for match in regex.finditer(text):
            val = match.group(0).strip()
            display_val = f"[{label}]" if (mask_pii and is_pii) else val
            spans.append({
                "text": display_val,
                "label": label,
                "start": match.start(),
                "end": match.end(),
                "is_pii": is_pii,
            })

    for match in PERSON_RE.finditer(text):
        person = match.group(1).strip()
        if person.lower() not in {"support team", "customer care", "billing team", "tech support"}:
            spans.append({
                "text": "[PERSON]" if mask_pii else person,
                "label": "PERSON",
                "start": match.start(1),
                "end": match.end(1),
                "is_pii": True,
            })

    # Deduplicate overlapping spans (prefer longer or higher-priority earlier match)
    spans.sort(key=lambda s: (s["start"], -(s["end"] - s["start"])))
    deduped: List[Dict] = []
    last_end = -1
    for s in spans:
        if s["start"] >= last_end:
            deduped.append(s)
            last_end = s["end"]
    return deduped
