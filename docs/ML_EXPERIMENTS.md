# ResolveIQ — ML Experiments & Evaluation Report

- **Model Version**: `v1.0.0`
- **Trained At**: `2026-12-30T15:41:21+00:00`
- **Dataset**: `support_tickets_dataset.csv` (1,200 generated → **1,111 unique** deduplicated tickets)
- **Split**: Stratified 80% Train / 20% Held-out Test (`223` test records, `random_state=42`)
- **Features**: `TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2, max_features=8000)`

> **Transparency Note:** The bundled dataset is a reproducible **synthetic** customer support dataset containing zero real personal information. Because category templates have distinct domain vocabulary, all models achieve very high category F1 on this synthetic benchmark. Replace `backend/data/support_tickets_dataset.csv` with a real historical dataset to retrain and obtain real-world generalization metrics.

## Category Classification Results (6 Classes, Held-out n=223)

| Algorithm | Accuracy | Macro Precision | Macro Recall | Macro-F1 | Weighted-F1 | Selected |
|---|---:|---:|---:|---:|---:|:---:|
| Multinomial Naive Bayes | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | |
| **Logistic Regression** | **100.00%** | **100.00%** | **100.00%** | **100.00%** | **100.00%** | **Yes** |
| Linear SVM | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | |
| Random Forest | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | |

*Logistic Regression was selected as the primary category classifier due to tied top Macro-F1 and native feature-weight explainability.*

## Priority Prediction Results (4 Classes, Held-out n=223)

| Algorithm | Accuracy | Macro Precision | Macro Recall | Macro-F1 | Weighted-F1 | Selected |
|---|---:|---:|---:|---:|---:|:---:|
| Multinomial Naive Bayes | 55.16% | 56.61% | 54.86% | 55.32% | 55.69% | |
| Logistic Regression | 55.61% | 57.24% | 57.51% | 56.44% | 56.30% | |
| Linear SVM | 56.95% | 59.31% | 54.72% | 56.14% | 56.17% | |
| **Random Forest** | **56.05%** | **61.65%** | **57.26%** | **57.82%** | **57.23%** | **Yes** |

*Priority prediction reflects genuine ambiguity between Medium/High tickets — demonstrating why ResolveIQ surfaces confidence bands and mandates human review rather than making irreversible automated decisions.*

## Saved Artifacts (`backend/app/ml/artifacts/`)

- `category_model.joblib`
- `priority_model.joblib`
- `model_metadata.json`
- `evaluation_report.json`
- `confusion_matrix_category.png`
- `confusion_matrix_priority.png`

## Reproducing Training

```bash
cd backend
PYTHONPATH=. python -m app.ml.training.generate_dataset
PYTHONPATH=. python -m app.ml.training.train_models
```
