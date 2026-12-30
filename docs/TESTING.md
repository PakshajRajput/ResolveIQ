# ResolveIQ — Testing Report

## Automated Backend Tests (`pytest`)

Run with:
```bash
cd backend
PYTHONPATH=. pytest -v
```

### Latest Test Run Results

**11 passed, 0 failed** in 4.67s:

1. `test_preprocessing_and_pii_masking` — PASSED
2. `test_language_detection` — PASSED
3. `test_keywords_extraction` — PASSED
4. `test_ner_extraction_and_masking` — PASSED
5. `test_sentiment_analysis` — PASSED
6. `test_health_endpoint` — PASSED
7. `test_unauthorized_access_blocked` — PASSED
8. `test_invalid_login_rejected` — PASSED
9. `test_rbac_analyst_cannot_upload_csv_or_edit_settings` — PASSED
10. `test_end_to_end_ticket_predict_feedback_flow` — PASSED
11. `test_csv_import_validation_rejects_bad_files` — PASSED

## Frontend Verification

- `npm run build` — verified cleanly in `frontend/`.
- GitHub Actions CI workflow configured at `.github/workflows/ci.yml` to run backend tests, frontend lint, and production build on every push and PR.
