"""Generate a realistic synthetic customer support ticket dataset for reproducible ML training.

Note: This dataset is explicitly synthetic and contains zero real personal information.
It can be replaced with any public CSV dataset containing subject, description, category, and priority.
"""
import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

RANDOM_SEED = 42

DEPARTMENTS = {
    "Billing & Payments": "Billing Operations",
    "Technical Issue": "Engineering Support",
    "Account & Access": "Identity & Access",
    "Feature Request": "Product Management",
    "Shipping & Delivery": "Logistics & Fulfillment",
    "Refund & Cancellation": "Customer Retention",
}

TEMPLATES = {
    "Billing & Payments": {
        "subjects": [
            "Double charged on my {plan}",
            "Invoice {inv} shows wrong amount",
            "Payment gateway declined my card for {plan}",
            "Unable to download tax invoice {inv}",
            "Unexpected renewal charge of {amount}",
            "Billing address update not reflecting on {inv}",
            "Failed auto-pay charge via {vendor}",
            "Promo code discount missing on checkout",
            "Credit note not applied to account balance",
            "Need itemized receipt for {amount} payment",
        ],
        "bodies": [
            "I noticed two identical charges of {amount} on my statement on {date}. Reference {inv}. Please reverse the duplicate charge immediately via {vendor}. Contact me at {email}.",
            "Our finance team received invoice {inv} for {amount}, which does not match our agreed {plan} pricing. We are in {loc} and need an updated invoice before {date}.",
            "Whenever I try to pay using {vendor} on the Billing Portal, the transaction fails with an authorization error. I called my bank and confirmed there is no block. Phone: {phone}.",
            "The {plan} auto-renewed on {date} for {amount} even though we switched to annual billing last month. Please check {inv} and send a corrected receipt.",
            "I applied a 20% discount coupon during Checkout, but my card was still charged the full {amount}. Please adjust {inv} or issue a credit memo.",
            "We need our VAT ID added to invoice {inv} for {org}. The Billing Portal keeps showing an error when saving tax settings.",
        ],
        "resolutions": [
            "Verified duplicate charge in payment gateway, issued reversal for duplicate transaction, and sent updated invoice PDF.",
            "Corrected pricing tier on account, regenerated accurate invoice, and confirmed finance team receipt.",
            "Cleared stale payment token and helped customer complete transaction successfully.",
        ],
        "priority_weights": {"Low": 0.15, "Medium": 0.40, "High": 0.30, "Critical": 0.15},
    },
    "Technical Issue": {
        "subjects": [
            "API v2 returning 500 Internal Server Error",
            "Web Dashboard freezes when exporting CSV",
            "Webhook deliveries failing since {date}",
            "Mobile App crashes on startup on {device}",
            "Slow loading times in analytics reports",
            "CSV Importer rejects valid UTF-8 files",
            "Production outage affecting {org} workspace",
            "Data sync stuck between Salesforce and ResolveIQ",
            "Search filters returning empty results",
            "SSL certificate warning on custom domain",
        ],
        "bodies": [
            "Since {date}, our integration with API v2 has been failing with HTTP 500 errors on every POST request. This is blocking live workflows for {org}. Please investigate urgently.",
            "Whenever I click export on the Web Dashboard, the browser tab freezes and crashes. I tested on Chrome and Firefox in {loc} with the same broken result.",
            "Our Webhook endpoint stopped receiving events after the update on {date}. Logs show timeout errors and retries are exhausted. Ref {inv}.",
            "After updating the {device} last night, it crashes immediately after login. Tried reinstalling twice with no success. Please fix this bug. Contact {email}.",
            "Our entire production team at {org} is locked out due to a complete service outage. Status page shows green, but API requests time out completely. Emergency escalation needed!",
            "The CSV Importer throws a parsing error on valid files under 2 MB. This worked fine last week. Ticket ref {inv}.",
        ],
        "resolutions": [
            "Identified regression in worker queue, rolled out hotfix, and confirmed error rate returned to 0%.",
            "Increased export streaming buffer limit and cleared corrupted browser cache state.",
            "Re-provisioned SSL certificate and verified webhook retry pipeline resumed delivery.",
        ],
        "priority_weights": {"Low": 0.10, "Medium": 0.30, "High": 0.35, "Critical": 0.25},
    },
    "Account & Access": {
        "subjects": [
            "Locked out of account after 2FA reset",
            "SSO SAML login failing with Okta",
            "Password reset email never arrives",
            "Need to transfer admin ownership for {org}",
            "New team member cannot accept invite link",
            "Suspicious login attempt from {loc}",
            "Unable to revoke old API key",
            "Role permissions not updating for manager",
            "Account suspended unexpectedly",
            "Email verification link expired immediately",
        ],
        "bodies": [
            "I lost access to my authenticator app and now 2FA prevents me from signing in to {plan}. Please verify my identity and reset MFA. Reach me at {phone} or {email}.",
            "Our SAML SSO integration with Okta stopped working on {date}. All 45 employees at {org} are receiving an invalid assertion error when logging in.",
            "I requested a password reset three times today but nothing arrives in my inbox or spam folder for {email}. Please help restore access.",
            "We received a security alert showing an unauthorized login attempt from {loc} on {date}. Please lock down our session tokens and audit access logs immediately!",
            "I invited a new analyst to our workspace, but clicking the invitation link shows 'token invalid'. Ref {inv}.",
            "Our account was disabled automatically without notice even though our {plan} is paid through next year. Urgent access restoration required.",
        ],
        "resolutions": [
            "Completed identity verification, reset 2FA enrollment, and confirmed successful login.",
            "Updated Okta IdP certificate metadata and verified SSO login for affected organization users.",
            "Revoked suspicious sessions, rotated credentials, and enabled enforced MFA policy.",
        ],
        "priority_weights": {"Low": 0.10, "Medium": 0.30, "High": 0.38, "Critical": 0.22},
    },
    "Feature Request": {
        "subjects": [
            "Add dark mode to the Web Dashboard",
            "Support bulk ticket assignment via API",
            "Requesting Slack notifications for escalations",
            "Custom SLA rules per customer tier",
            "Export analytics charts directly to PDF",
            "Keyboard shortcuts for faster ticket triage",
            "Allow custom fields on ticket intake form",
            "Add scheduled weekly email digests",
            "Support Jira two-way status synchronization",
            "Multi-language UI support request",
        ],
        "bodies": [
            "Our team loves using ResolveIQ every day! It would be wonderful if you could add a dark mode option to the Web Dashboard for agents working night shifts.",
            "Could you consider adding a bulk assignment endpoint to API v2? Right now we have to update tickets one by one, which slows down {org} operations.",
            "We would really appreciate native Slack integration so support managers receive instant alerts when a critical ticket arrives.",
            "Thank you for the great product! Having custom SLA thresholds per customer tier would make our Enterprise workflow much smoother. Best regards, {email}.",
            "Would love to see scheduled PDF reports sent automatically every Monday morning to our leadership team in {loc}.",
            "Adding Jira two-way sync would save our engineering team hours every week. Please share if this is on your roadmap.",
        ],
        "resolutions": [
            "Logged feature request in product backlog, tagged customer account for beta updates, and shared roadmap timeline.",
            "Documented API use case with Product Management and provided a temporary webhook workaround.",
            "Confirmed enhancement is scheduled for an upcoming quarterly release and thanked customer for feedback.",
        ],
        "priority_weights": {"Low": 0.55, "Medium": 0.35, "High": 0.08, "Critical": 0.02},
    },
    "Shipping & Delivery": {
        "subjects": [
            "Package {order} delayed in transit",
            "Wrong item delivered in order {order}",
            "Tracking number not updating with {carrier}",
            "Damaged box received for shipment {order}",
            "Need to change delivery address for {order}",
            "Order {order} marked delivered but missing",
            "Express shipping fee refund for late delivery",
            "Customs hold on international shipment to {loc}",
            "Missing hardware accessories in package {order}",
            "Schedule redelivery for missed attempt",
        ],
        "bodies": [
            "My order {order} shipped via {carrier} on {date} has been stuck at the sorting facility for 6 days. We need this delivered to {loc} urgently. Contact {phone}.",
            "I ordered the Pro hardware kit under {order}, but received a completely different accessory today. Please send the correct replacement and a return label.",
            "The {carrier} tracking link for {order} says delivered on {date}, but nothing is at our reception desk at {org}. Please investigate immediately!",
            "Our shipment {order} arrived with a crushed box and broken screen. Attached photos are ready to share. Please arrange a replacement shipment.",
            "I accidentally entered an old office address in {loc} for order {order}. Can we reroute the package before {carrier} dispatches it tomorrow?",
            "Customs in {loc} is requesting an additional commercial invoice for {order}. Please email the document to {email} as soon as possible.",
        ],
        "resolutions": [
            "Opened trace claim with carrier, dispatched priority replacement shipment, and shared new tracking number.",
            "Verified warehouse packing error, issued prepaid return label, and expedited correct item.",
            "Provided customs clearance documentation directly to carrier broker and confirmed delivery release.",
        ],
        "priority_weights": {"Low": 0.15, "Medium": 0.42, "High": 0.33, "Critical": 0.10},
    },
    "Refund & Cancellation": {
        "subjects": [
            "Cancel my {plan} subscription immediately",
            "Refund not received after 14 days for {inv}",
            "Requesting full refund due to service issues",
            "Accidental annual upgrade refund request",
            "Downgrade from Enterprise Plan to Starter Plan",
            "Partial refund for unused seats on {inv}",
            "Cancel duplicate order {order} before shipping",
            "Refund status check for canceled account",
            "Charged after completing cancellation on {date}",
            "Termination notice and data export request",
        ],
        "bodies": [
            "I canceled my {plan} on {date} and received a confirmation email, yet I still have not received my refund of {amount} for {inv}. Please process this immediately.",
            "Please cancel our subscription for {org} effective today. The platform does not meet our current budget and we want to avoid the next billing cycle.",
            "I accidentally clicked annual billing instead of monthly on the Checkout page. Could you kindly refund the difference of {amount} and switch me back? Email: {email}.",
            "I am very frustrated — I requested cancellation two weeks ago and you charged me {amount} again on {date}! I demand an immediate full refund or I will file a chargeback.",
            "We reduced our team size from 20 to 8 users and are requesting a prorated refund for the unused seats on invoice {inv}.",
            "Please cancel order {order} before it ships out to {loc} and confirm when the {amount} refund will hit my card.",
        ],
        "resolutions": [
            "Processed refund to original payment method, confirmed cancellation effective date, and sent confirmation receipt.",
            "Issued prorated credit for unused seats and adjusted next billing cycle seat count.",
            "Escalated delayed refund to payment processor and verified settlement completed.",
        ],
        "priority_weights": {"Low": 0.18, "Medium": 0.42, "High": 0.28, "Critical": 0.12},
    },
}

PLANS = ["Starter Plan", "Pro Plan", "Business Plan", "Enterprise Plan"]
VENDORS = ["Stripe", "PayPal", "Razorpay"]
CARRIERS = ["FedEx", "UPS", "DHL"]
DEVICES = ["iOS App", "Android App", "Mobile App", "Desktop App"]
ORGS = ["Acme Corp.", "Northwind Technologies", "Globex Systems", "Initech Labs", "Vertex Solutions", "Horizon Group"]
LOCATIONS = ["New York", "San Francisco", "London", "Bengaluru", "Mumbai", "Toronto", "Berlin", "Singapore", "Austin"]
AMOUNTS = ["$29.00", "$79.00", "$149.00", "$299.00", "$499.00", "$1,200.00", "$2,450.00"]
FIRST_NAMES = ["Aarav", "Priya", "Maya", "Liam", "Noah", "Sofia", "Ethan", "Zara", "Rohan", "Ananya", "Lucas", "Chloe"]
LAST_NAMES = ["Sharma", "Patel", "Carter", "Nguyen", "Brooks", "Khan", "Rivera", "Kim", "Mehta", "Foster", "Reed", "Singh"]

PRIORITY_BOOST_WORDS = {
    "outage": "Critical",
    "locked out": "Critical",
    "unauthorized": "Critical",
    "emergency": "Critical",
    "chargeback": "High",
    "immediately": "High",
    "blocked": "High",
    "blocking": "High",
    "security alert": "Critical",
    "love": "Low",
    "would be wonderful": "Low",
    "roadmap": "Low",
}


def pick_priority(rng: random.Random, weights: dict, text: str) -> str:
    low_text = text.lower()
    for phrase, forced in PRIORITY_BOOST_WORDS.items():
        if phrase in low_text:
            return forced
    labels = list(weights.keys())
    probs = list(weights.values())
    return rng.choices(labels, weights=probs, k=1)[0]


def generate_rows(count: int, seed: int = RANDOM_SEED):
    rng = random.Random(seed)
    categories = list(TEMPLATES.keys())
    base_date = datetime(2026, 9, 15, 9, 0, tzinfo=timezone.utc)
    rows = []

    for i in range(1, count + 1):
        category = categories[(i - 1) % len(categories)] if i <= len(categories) * 150 else rng.choice(categories)
        tpl = TEMPLATES[category]
        fn = rng.choice(FIRST_NAMES)
        ln = rng.choice(LAST_NAMES)
        org = rng.choice(ORGS)
        loc = rng.choice(LOCATIONS)
        plan = rng.choice(PLANS)
        vendor = rng.choice(VENDORS)
        carrier = rng.choice(CARRIERS)
        device = rng.choice(DEVICES)
        amount = rng.choice(AMOUNTS)
        inv = f"INV-{rng.randint(10000, 99999)}"
        order = f"ORD-{rng.randint(100000, 999999)}"
        days_ago = rng.randint(1, 110)
        created_dt = base_date + timedelta(days=days_ago, hours=rng.randint(0, 23), minutes=rng.randint(0, 59))
        date_str = created_dt.strftime("%Y-%m-%d")
        email = f"{fn.lower()}.{ln.lower()}.{rng.randint(10,99)}@example.com"
        phone = f"+1-555-{rng.randint(200,999)}-{rng.randint(1000,9999)}"

        fmt = dict(
            plan=plan, vendor=vendor, carrier=carrier, device=device, org=org,
            loc=loc, amount=amount, inv=inv, order=order, date=date_str,
            email=email, phone=phone,
        )

        subject = rng.choice(tpl["subjects"]).format(**fmt)
        body = rng.choice(tpl["bodies"]).format(**fmt)
        # Add natural variation so duplicates are avoided
        if rng.random() < 0.35:
            extras = [
                f" Customer reference: {fn} {ln}.",
                f" Please escalate this to {DEPARTMENTS[category]}.",
                f" This happened again after my previous follow-up.",
                f" Appreciate a quick response on this matter.",
                f" Ticket opened from {loc} office.",
                f" Our team is waiting for an update.",
            ]
            body += rng.choice(extras)

        priority = pick_priority(rng, tpl["priority_weights"], f"{subject} {body}")
        resolution = rng.choice(tpl["resolutions"])
        channel = rng.choice(["Email", "Web", "Chat", "API", "Phone"])

        rows.append({
            "subject": subject,
            "description": body,
            "category": category,
            "priority": priority,
            "customer_id": f"CUST-{1000 + (i % 180)}",
            "customer_name": f"{fn} {ln}",
            "customer_email": email,
            "channel": channel,
            "resolution_summary": resolution,
            "created_at": created_dt.isoformat(),
        })

    rng.shuffle(rows)
    return rows


def main():
    data_dir = Path(__file__).resolve().parents[3] / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    train_path = data_dir / "support_tickets_dataset.csv"
    rows = generate_rows(1200, seed=RANDOM_SEED)
    fieldnames = [
        "subject", "description", "category", "priority",
        "customer_id", "customer_name", "customer_email", "channel",
        "resolution_summary", "created_at",
    ]
    with train_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    sample_path = data_dir / "sample_upload_tickets.csv"
    sample_rows = generate_rows(25, seed=99)
    with sample_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(sample_rows)

    print(f"Generated {len(rows)} training records -> {train_path}")
    print(f"Generated {len(sample_rows)} sample upload records -> {sample_path}")


if __name__ == "__main__":
    main()
