# ResolveIQ System Architecture

ResolveIQ uses a **modular monolithic architecture** separating REST routing, business services, NLP inference, and database persistence.

```text
Next.js 15 Frontend (TypeScript, Tailwind, Recharts)
        │  REST / JSON (Bearer JWT)
        ▼
FastAPI Backend (/api/v1)
  ├── api/routes/      auth, tickets, nlp, imports, analytics, models, settings
  ├── services/        ticket_service, triage_service, sentiment_service,
  │                    similarity_service, import_service, analytics_service
  ├── ml/
  │   ├── preprocessing/  text_cleaner.py, ner.py
  │   ├── training/       generate_dataset.py, train_models.py
  │   └── artifacts/      *.joblib, model_metadata.json, evaluation_report.json, *.png
  └── models/          SQLAlchemy ORM (13 relational tables)
        │
        ▼
PostgreSQL (Neon in production; SQLite supported for local dev)
```

## Security & Data Isolation

- Passwords hashed with `bcrypt` via `passlib`.
- Stateless JWT tokens validated on every protected endpoint via `get_current_user`.
- Backend-enforced RBAC via `require_roles(...)`.
- Every query filters by `organization_id`.
- Analyst role receives PII-redacted ticket descriptions and emails (`[EMAIL]`, `[PHONE]`, `[REDACTED]`).
- Original AI predictions in `predictions` are immutable; human overrides are recorded in `ticket_feedback`.
- Ticket text is treated strictly as untrusted data — never interpreted as executable instructions.
