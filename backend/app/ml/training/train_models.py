"""Train, compare, evaluate, and persist ResolveIQ NLP classification models.

Algorithms compared:
- Multinomial Naive Bayes (baseline)
- Logistic Regression (primary interpretable classifier)
- Linear SVM (calibrated for probability outputs)
- Random Forest (ensemble comparison)
"""
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Tuple

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from app.ml.preprocessing.text_cleaner import preprocess_for_ml

RANDOM_SEED = 42
MODEL_VERSION = "v1.0.0"


def build_candidates() -> Dict[str, Any]:
    return {
        "Multinomial Naive Bayes": MultinomialNB(alpha=0.5),
        "Logistic Regression": LogisticRegression(
            C=2.5, max_iter=1000, class_weight="balanced", random_state=RANDOM_SEED
        ),
        "Linear SVM": CalibratedClassifierCV(
            LinearSVC(C=1.0, class_weight="balanced", random_state=RANDOM_SEED), cv=3
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=180, max_depth=32, class_weight="balanced", random_state=RANDOM_SEED, n_jobs=-1
        ),
    }


def plot_confusion_matrix(cm: np.ndarray, labels: list, title: str, output_path: Path):
    fig, ax = plt.subplots(figsize=(7.5, 6))
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
    ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    ax.set(
        xticks=np.arange(cm.shape[1]),
        yticks=np.arange(cm.shape[0]),
        xticklabels=labels,
        yticklabels=labels,
        title=title,
        ylabel="True label",
        xlabel="Predicted label",
    )
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right", rotation_mode="anchor")
    thresh = cm.max() / 2.0 if cm.max() > 0 else 0.5
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(
                j, i, format(cm[i, j], "d"),
                ha="center", va="center",
                color="white" if cm[i, j] > thresh else "#0f172a",
                fontsize=9,
            )
    fig.tight_layout()
    fig.savefig(output_path, dpi=140)
    plt.close(fig)


def evaluate_task(
    task_name: str,
    X_train: pd.Series,
    X_test: pd.Series,
    y_train: pd.Series,
    y_test: pd.Series,
    artifacts_dir: Path,
) -> Tuple[str, Pipeline, Dict[str, Any]]:
    labels = sorted(y_train.unique().tolist())
    candidates = build_candidates()
    results = []
    pipelines: Dict[str, Pipeline] = {}

    for name, clf in candidates.items():
        pipe = Pipeline([
            (
                "tfidf",
                TfidfVectorizer(
                    ngram_range=(1, 2),
                    sublinear_tf=True,
                    min_df=2,
                    max_features=8000,
                ),
            ),
            ("clf", clf),
        ])
        pipe.fit(X_train, y_train)
        preds = pipe.predict(X_test)

        acc = float(accuracy_score(y_test, preds))
        macro_p = float(precision_score(y_test, preds, average="macro", zero_division=0))
        macro_r = float(recall_score(y_test, preds, average="macro", zero_division=0))
        macro_f1 = float(f1_score(y_test, preds, average="macro", zero_division=0))
        weighted_f1 = float(f1_score(y_test, preds, average="weighted", zero_division=0))
        report = classification_report(y_test, preds, labels=labels, output_dict=True, zero_division=0)
        cm = confusion_matrix(y_test, preds, labels=labels)

        results.append({
            "algorithm": name,
            "accuracy": round(acc, 4),
            "macro_precision": round(macro_p, 4),
            "macro_recall": round(macro_r, 4),
            "macro_f1": round(macro_f1, 4),
            "weighted_f1": round(weighted_f1, 4),
            "report": report,
            "confusion_matrix": cm.tolist(),
            "labels": labels,
            "is_selected": False,
        })
        pipelines[name] = pipe

    # Select best model by macro-F1 (prefer Logistic Regression on ties for interpretability)
    def score_key(item):
        tie_break = 1 if item["algorithm"] == "Logistic Regression" else 0
        return (round(item["macro_f1"], 3), tie_break, item["accuracy"])

    best = max(results, key=score_key)
    for r in results:
        if r["algorithm"] == best["algorithm"]:
            r["is_selected"] = True

    cm_arr = np.array(best["confusion_matrix"])
    plot_confusion_matrix(
        cm_arr,
        labels,
        f"ResolveIQ {task_name.title()} Confusion Matrix ({best['algorithm']})",
        artifacts_dir / f"confusion_matrix_{task_name}.png",
    )

    return best["algorithm"], pipelines[best["algorithm"]], {
        "task": task_name,
        "selected_algorithm": best["algorithm"],
        "labels": labels,
        "models": results,
    }


def train_and_save(dataset_path: Path | None = None, artifacts_dir: Path | None = None) -> Dict[str, Any]:
    root = Path(__file__).resolve().parents[3]
    dataset_path = dataset_path or (root / "data" / "support_tickets_dataset.csv")
    artifacts_dir = artifacts_dir or (Path(__file__).resolve().parents[1] / "artifacts")
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    if not dataset_path.exists():
        from app.ml.training.generate_dataset import main as gen_main
        gen_main()

    df = pd.read_csv(dataset_path)
    df = df.dropna(subset=["subject", "description", "category", "priority"]).copy()
    df["raw_text"] = df["subject"].astype(str) + " " + df["description"].astype(str)
    df["clean_text"] = df["raw_text"].apply(preprocess_for_ml)
    df = df.drop_duplicates(subset=["clean_text"]).reset_index(drop=True)

    # Category split (stratified, held-out 20% test)
    Xc_train, Xc_test, yc_train, yc_test = train_test_split(
        df["clean_text"], df["category"], test_size=0.20, random_state=RANDOM_SEED, stratify=df["category"]
    )
    cat_algo, cat_pipe, cat_eval = evaluate_task("category", Xc_train, Xc_test, yc_train, yc_test, artifacts_dir)

    # Priority split (stratified, held-out 20% test)
    Xp_train, Xp_test, yp_train, yp_test = train_test_split(
        df["clean_text"], df["priority"], test_size=0.20, random_state=RANDOM_SEED, stratify=df["priority"]
    )
    pri_algo, pri_pipe, pri_eval = evaluate_task("priority", Xp_train, Xp_test, yp_train, yp_test, artifacts_dir)

    joblib.dump(cat_pipe, artifacts_dir / "category_model.joblib")
    joblib.dump(pri_pipe, artifacts_dir / "priority_model.joblib")

    trained_at = datetime.now(timezone.utc).isoformat()
    metadata = {
        "model_version": MODEL_VERSION,
        "trained_at": trained_at,
        "dataset_name": dataset_path.name,
        "dataset_size": int(len(df)),
        "train_size": int(len(Xc_train)),
        "test_size": int(len(Xc_test)),
        "random_seed": RANDOM_SEED,
        "category_algorithm": cat_algo,
        "priority_algorithm": pri_algo,
        "categories": cat_eval["labels"],
        "priorities": pri_eval["labels"],
        "synthetic_dataset": True,
        "note": "Trained on local reproducible synthetic customer support dataset. Replace CSV to retrain on real historical tickets.",
    }
    eval_report = {
        "model_version": MODEL_VERSION,
        "trained_at": trained_at,
        "dataset_name": dataset_path.name,
        "dataset_size": int(len(df)),
        "test_size": int(len(Xc_test)),
        "category": cat_eval,
        "priority": pri_eval,
    }

    (artifacts_dir / "model_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    (artifacts_dir / "evaluation_report.json").write_text(json.dumps(eval_report, indent=2), encoding="utf-8")

    print(f"[ResolveIQ ML] Trained {MODEL_VERSION} on {len(df)} unique tickets")
    print(f"  Category model selected: {cat_algo} (macro-F1={max(m['macro_f1'] for m in cat_eval['models'] if m['is_selected']):.4f})")
    print(f"  Priority model selected: {pri_algo} (macro-F1={max(m['macro_f1'] for m in pri_eval['models'] if m['is_selected']):.4f})")
    print(f"  Artifacts saved to: {artifacts_dir}")
    return eval_report


if __name__ == "__main__":
    train_and_save()
