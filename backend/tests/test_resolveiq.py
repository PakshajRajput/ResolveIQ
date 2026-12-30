"""Unit, integration, and security tests for ResolveIQ."""
import io
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.ml.preprocessing.ner import extract_entities
from app.ml.preprocessing.text_cleaner import detect_language, extract_keywords, mask_pii, preprocess_for_ml
from app.services.sentiment_service import analyze_sentiment


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def auth_header(client: TestClient, email: str, password: str) -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# --- Unit Tests ---

def test_preprocessing_and_pii_masking():
    raw = "<p>Visit https://example.com or email jane.doe@test.org or call +1-555-234-5678. Cannot login!</p>"
    cleaned = preprocess_for_ml(raw)
    assert "cannot" in cleaned  # negation preserved
    assert "jane.doe@test.org" not in cleaned
    masked = mask_pii(raw)
    assert "[EMAIL]" in masked
    assert "[PHONE]" in masked


def test_language_detection():
    lang, supported = detect_language("My payment failed on invoice INV-12345 and I need help urgently.")
    assert lang == "en" and supported is True

    hi_lang, hi_supported = detect_language("मेरा भुगतान विफल हो गया है कृपया मेरी सहायता करें")
    assert hi_lang == "hi" and hi_supported is False


def test_keywords_extraction():
    kws = extract_keywords("Duplicate charge on invoice INV-1002 via Stripe payment gateway charge error", top_n=5)
    assert len(kws) > 0
    assert "charge" in kws


def test_ner_extraction_and_masking():
    text = "Order ORD-998812 for $149.00 failed via Stripe on 2026-12-10. Email alice@acme.com."
    ents = extract_entities(text, mask_pii=False)
    labels = {e["label"] for e in ents}
    assert "IDENTIFIER" in labels
    assert "AMOUNT" in labels
    assert "EMAIL" in labels
    assert "DATE" in labels

    masked_ents = extract_entities(text, mask_pii=True)
    email_ent = next(e for e in masked_ents if e["label"] == "EMAIL")
    assert email_ent["text"] == "[EMAIL]"


def test_sentiment_analysis():
    pos = analyze_sentiment("Thank you so much! Your team is amazing and resolved this wonderfully.")
    assert pos["label"] == "Positive"
    neg = analyze_sentiment("This is terrible and completely broken. I am furious about this outage!")
    assert neg["label"] == "Negative"
    empty = analyze_sentiment("")
    assert empty["label"] == "Neutral"


# --- Integration & Security Tests ---

def test_health_endpoint(client: TestClient):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["database_connected"] is True
    assert body["models_loaded"] is True


def test_unauthorized_access_blocked(client: TestClient):
    res = client.get("/api/v1/tickets")
    assert res.status_code == 401


def test_invalid_login_rejected(client: TestClient):
    res = client.post("/api/v1/auth/login", json={"email": "admin@resolveiq.ai", "password": "WrongPassword"})
    assert res.status_code == 401


def test_rbac_analyst_cannot_upload_csv_or_edit_settings(client: TestClient):
    headers = auth_header(client, "analyst@resolveiq.ai", "Analyst@123")
    res_settings = client.patch("/api/v1/settings", headers=headers, json={"high_confidence_threshold": 0.9})
    assert res_settings.status_code == 403

    fake_csv = io.BytesIO(b"subject,description\nTest,Test description\n")
    res_upload = client.post(
        "/api/v1/imports",
        headers=headers,
        files={"file": ("test.csv", fake_csv, "text/csv")},
    )
    assert res_upload.status_code == 403


def test_end_to_end_ticket_predict_feedback_flow(client: TestClient):
    headers = auth_header(client, "admin@resolveiq.ai", "Admin@123")

    # Create ticket with live AI prediction
    create_res = client.post(
        "/api/v1/tickets",
        headers=headers,
        json={
            "subject": "Pytest double charge on Pro Plan",
            "description": "I was billed $149.00 twice on 2026-12-20 via Stripe for INV-77889. Please refund.",
            "customer_name": "Test Customer",
            "customer_email": "pytest@example.com",
            "run_ai": True,
        },
    )
    assert create_res.status_code == 201, create_res.text
    ticket = create_res.json()
    tid = ticket["id"]
    assert ticket["latest_prediction"] is not None
    assert ticket["latest_prediction"]["predicted_category"] == "Billing & Payments"
    orig_pred_cat = ticket["latest_prediction"]["predicted_category"]

    # Update status and verify history
    st_res = client.post(f"/api/v1/tickets/{tid}/status", headers=headers, json={"status": "In Progress"})
    assert st_res.status_code == 200
    assert st_res.json()["status"] == "In Progress"

    hist_res = client.get(f"/api/v1/tickets/{tid}/history", headers=headers)
    assert hist_res.status_code == 200
    assert any(e["event_type"] == "status_changed" for e in hist_res.json())

    # Submit human override feedback and ensure original prediction is preserved
    fb_res = client.post(
        "/api/v1/models/feedback",
        headers=headers,
        json={
            "ticket_id": tid,
            "prediction_id": ticket["latest_prediction"]["id"],
            "corrected_category": "Refund & Cancellation",
            "corrected_priority": "High",
            "reason": "Customer explicitly asked for refund.",
            "accepted": False,
        },
    )
    assert fb_res.status_code == 201
    after = client.get(f"/api/v1/tickets/{tid}", headers=headers).json()
    assert after["category"] == "Refund & Cancellation"
    assert after["latest_prediction"]["predicted_category"] == orig_pred_cat

    # Similar ticket lookup
    sim_res = client.post(
        "/api/v1/nlp/similar",
        headers=headers,
        json={"subject": "Double charge Stripe", "description": "Two identical charges on statement", "top_k": 3},
    )
    assert sim_res.status_code == 200
    assert len(sim_res.json()["similar_tickets"]) > 0

    # Analytics reflects real DB
    ov_res = client.get("/api/v1/analytics/overview", headers=headers)
    assert ov_res.status_code == 200
    assert ov_res.json()["total_tickets"] >= 1

    # Soft delete cleanup
    del_res = client.delete(f"/api/v1/tickets/{tid}", headers=headers)
    assert del_res.status_code == 200


def test_csv_import_validation_rejects_bad_files(client: TestClient):
    headers = auth_header(client, "admin@resolveiq.ai", "Admin@123")
    res_ext = client.post(
        "/api/v1/imports",
        headers=headers,
        files={"file": ("notes.txt", io.BytesIO(b"hello"), "text/plain")},
    )
    assert res_ext.status_code == 400

    res_empty = client.post(
        "/api/v1/imports",
        headers=headers,
        files={"file": ("empty.csv", io.BytesIO(b""), "text/csv")},
    )
    assert res_empty.status_code == 400


def test_public_registration_creates_isolated_workspace(client: TestClient):
    import uuid
    email = f"newuser-{uuid.uuid4().hex[:6]}@example.com"
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alex Morgan",
            "email": email,
            "password": "StrongPassword@1",
            "organization_name": f"Alex Test Org {uuid.uuid4().hex[:4]}",
        },
    )
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["user"]["email"] == email
    assert body["user"]["role"] == "admin"

    # Duplicate email rejected
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alex Again",
            "email": email,
            "password": "StrongPassword@1",
        },
    )
    assert dup.status_code == 409

    # New workspace starts completely isolated with 0 tickets
    new_headers = {"Authorization": f"Bearer {body['access_token']}"}
    tickets_res = client.get("/api/v1/tickets", headers=new_headers)
    assert tickets_res.status_code == 200
    assert tickets_res.json()["total"] == 0
