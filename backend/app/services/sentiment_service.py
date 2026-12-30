from typing import Any, Dict

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from app.ml.preprocessing.text_cleaner import detect_language

_analyzer = SentimentIntensityAnalyzer()


def analyze_sentiment(text: str) -> Dict[str, Any]:
    if not text or not text.strip():
        return {
            "label": "Neutral",
            "compound": 0.0,
            "pos": 0.0,
            "neu": 1.0,
            "neg": 0.0,
            "interpretation": "Empty or insufficient text for sentiment analysis.",
            "language": "unknown",
            "is_supported": True,
        }

    lang, is_supported = detect_language(text)
    if not is_supported:
        return {
            "label": "Neutral",
            "compound": 0.0,
            "pos": 0.0,
            "neu": 1.0,
            "neg": 0.0,
            "interpretation": f"Language '{lang}' is not currently supported by English VADER sentiment analysis.",
            "language": lang,
            "is_supported": False,
        }

    scores = _analyzer.polarity_scores(text)
    compound = float(scores["compound"])
    if compound >= 0.05:
        label = "Positive"
        interpretation = "Customer tone appears appreciative or positive."
    elif compound <= -0.05:
        label = "Negative"
        interpretation = "Customer tone indicates frustration, dissatisfaction, or urgency."
    else:
        label = "Neutral"
        interpretation = "Customer tone appears factual and neutral."

    return {
        "label": label,
        "compound": round(compound, 4),
        "pos": round(float(scores["pos"]), 4),
        "neu": round(float(scores["neu"]), 4),
        "neg": round(float(scores["neg"]), 4),
        "interpretation": interpretation,
        "language": lang,
        "is_supported": True,
    }
