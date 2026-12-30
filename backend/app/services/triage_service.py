import json
from typing import Any, Dict, List, Optional

import joblib
import numpy as np

from app.core.config import settings
from app.ml.preprocessing.ner import extract_entities
from app.ml.preprocessing.text_cleaner import detect_language, extract_keywords, preprocess_for_ml
from app.services.sentiment_service import analyze_sentiment

DEPARTMENT_MAP = {
    "Billing & Payments": "Billing Operations",
    "Technical Issue": "Engineering Support",
    "Account & Access": "Identity & Access",
    "Feature Request": "Product Management",
    "Shipping & Delivery": "Logistics & Fulfillment",
    "Refund & Cancellation": "Customer Retention",
}


class TriageEngine:
    def __init__(self):
        self.category_model = None
        self.priority_model = None
        self.metadata: Dict[str, Any] = {}
        self.evaluation_report: Dict[str, Any] = {}
        self.loaded = False

    def load(self) -> bool:
        artifacts = settings.artifacts_path
        cat_path = artifacts / "category_model.joblib"
        pri_path = artifacts / "priority_model.joblib"
        meta_path = artifacts / "model_metadata.json"
        eval_path = artifacts / "evaluation_report.json"

        if not cat_path.exists() or not pri_path.exists():
            self.loaded = False
            return False

        self.category_model = joblib.load(cat_path)
        self.priority_model = joblib.load(pri_path)
        if meta_path.exists():
            self.metadata = json.loads(meta_path.read_text(encoding="utf-8"))
        if eval_path.exists():
            self.evaluation_report = json.loads(eval_path.read_text(encoding="utf-8"))
        self.loaded = True
        return True

    def ensure_loaded(self) -> None:
        if not self.loaded:
            if not self.load():
                raise RuntimeError(
                    "ML model artifacts are not loaded. Run `python -m app.ml.training.train_models` first."
                )

    @property
    def model_version(self) -> str:
        return self.metadata.get("model_version", "v1.0.0")

    def _explain_linear_prediction(
        self, pipeline, clean_text: str, predicted_label: str, top_k: int = 8
    ) -> List[Dict[str, Any]]:
        """Extract feature-level contribution scores for interpretable linear models."""
        try:
            vectorizer = pipeline.named_steps["tfidf"]
            clf = pipeline.named_steps["clf"]
            if not hasattr(clf, "coef_") or not hasattr(clf, "classes_"):
                return []

            vec = vectorizer.transform([clean_text])
            feature_names = vectorizer.get_feature_names_out()
            class_idx = list(clf.classes_).index(predicted_label)
            coefs = clf.coef_[class_idx] if clf.coef_.ndim > 1 else clf.coef_

            nonzero_idx = vec.nonzero()[1]
            contributions = []
            for idx in nonzero_idx:
                weight = float(vec[0, idx] * coefs[idx])
                contributions.append({
                    "feature": str(feature_names[idx]),
                    "contribution": round(weight, 4),
                    "direction": "supports" if weight >= 0 else "opposes",
                })
            contributions.sort(key=lambda x: abs(x["contribution"]), reverse=True)
            return contributions[:top_k]
        except Exception:
            return []

    def _confidence_band(
        self, confidence: float, high_threshold: Optional[float] = None, medium_threshold: Optional[float] = None
    ) -> str:
        hi = high_threshold if high_threshold is not None else settings.HIGH_CONFIDENCE_THRESHOLD
        med = medium_threshold if medium_threshold is not None else settings.MEDIUM_CONFIDENCE_THRESHOLD
        if confidence >= hi:
            return "high"
        if confidence >= med:
            return "medium"
        return "low"

    def predict(
        self,
        subject: str,
        description: str,
        high_threshold: Optional[float] = None,
        medium_threshold: Optional[float] = None,
        mask_pii_entities: bool = False,
    ) -> Dict[str, Any]:
        self.ensure_loaded()
        raw_text = f"{subject or ''} {description or ''}".strip()
        lang, is_supported = detect_language(raw_text)
        clean_text = preprocess_for_ml(raw_text)

        if not clean_text:
            return {
                "model_version": self.model_version,
                "predicted_category": "Technical Issue",
                "category_confidence": 0.0,
                "category_probabilities": {},
                "predicted_priority": "Medium",
                "priority_confidence": 0.0,
                "priority_probabilities": {},
                "confidence_band": "low",
                "recommended_department": "General Support",
                "top_features": [],
                "sentiment": analyze_sentiment(raw_text),
                "entities": [],
                "keywords": [],
                "language": lang,
                "is_supported_language": is_supported,
            }

        cat_probs_arr = self.category_model.predict_proba([clean_text])[0]
        cat_classes = [str(c) for c in self.category_model.classes_]
        cat_idx = int(np.argmax(cat_probs_arr))
        pred_cat = cat_classes[cat_idx]
        cat_conf = float(cat_probs_arr[cat_idx])
        cat_probs = {
            c: round(float(p), 4)
            for c, p in sorted(zip(cat_classes, cat_probs_arr), key=lambda kv: kv[1], reverse=True)
        }

        pri_probs_arr = self.priority_model.predict_proba([clean_text])[0]
        pri_classes = [str(c) for c in self.priority_model.classes_]
        pri_idx = int(np.argmax(pri_probs_arr))
        pred_pri = pri_classes[pri_idx]
        pri_conf = float(pri_probs_arr[pri_idx])
        pri_probs = {
            c: round(float(p), 4)
            for c, p in sorted(zip(pri_classes, pri_probs_arr), key=lambda kv: kv[1], reverse=True)
        }

        # Note: business rule from PRD — sentiment MUST NOT overwrite priority!
        sentiment = analyze_sentiment(raw_text)
        entities = extract_entities(description or raw_text, mask_pii=mask_pii_entities)
        keywords = extract_keywords(raw_text, top_n=8)
        top_features = self._explain_linear_prediction(self.category_model, clean_text, pred_cat, top_k=8)

        band = self._confidence_band(cat_conf, high_threshold, medium_threshold)
        if not is_supported:
            band = "low"

        return {
            "model_version": self.model_version,
            "predicted_category": pred_cat,
            "category_confidence": round(cat_conf, 4),
            "category_probabilities": cat_probs,
            "predicted_priority": pred_pri,
            "priority_confidence": round(pri_conf, 4),
            "priority_probabilities": pri_probs,
            "confidence_band": band,
            "recommended_department": DEPARTMENT_MAP.get(pred_cat, "General Support"),
            "top_features": top_features,
            "sentiment": sentiment,
            "entities": entities,
            "keywords": keywords,
            "language": lang,
            "is_supported_language": is_supported,
        }


triage_engine = TriageEngine()
