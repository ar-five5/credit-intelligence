"""Synthetic lending-policy corpus for the credit-policy assistant (RAG demo). These are
FICTIONAL policies written for this hackathon prototype only — not real lender policy.
"""

SYNTHETIC_POLICY_DOCS = [
    {
        "title": "Alternative Data Eligibility",
        "chunk_text": (
            "Applicants without a traditional credit bureau file (thin-file or no-file) may be "
            "assessed using alternative data signals: mobile recharge frequency and regularity, "
            "utility bill payment timeliness, UPI transaction count and variance, rent payment "
            "consistency, and device/app tenure. At least 3 of these 5 signal categories must be "
            "present with a minimum of 3 months of history for the application to be eligible for "
            "automated assessment; otherwise it is routed to manual underwriting."
        ),
    },
    {
        "title": "Risk Score Decision Thresholds",
        "chunk_text": (
            "The automated risk score ranges from 0 (lowest risk) to 1 (highest risk). Scores "
            "below 0.35 are auto-approved. Scores between 0.35 and 0.60 are routed to manual "
            "review by a loan officer, who must consider the SHAP explanation before making a "
            "final decision. Scores at or above 0.60 are auto-declined, but the applicant may "
            "request a manual re-review within 30 days."
        ),
    },
    {
        "title": "Proxy Discrimination Monitoring",
        "chunk_text": (
            "The model does not use region, religion, gender, or caste as an input feature. "
            "However, alternative-data proxies (e.g., utility bill timeliness, device tenure) can "
            "correlate with protected attributes due to infrastructure or access disparities. The "
            "compliance team must review the approval-rate disparate-impact ratio (4/5ths rule) "
            "by region at least monthly, and evaluate a mitigated feature set if any group's "
            "approval rate falls below 80% of the highest-approval group."
        ),
    },
    {
        "title": "Right to Explanation and Re-Review",
        "chunk_text": (
            "Every applicant is entitled to a plain-language explanation of their decision, "
            "including the top factors that increased or decreased their risk score, derived "
            "directly from the model's SHAP contribution values. Any past decision can be "
            "re-explained on demand using the model version and inputs recorded at decision time, "
            "even after the underlying model has since been retrained."
        ),
    },
    {
        "title": "Audit Record Retention",
        "chunk_text": (
            "Every risk assessment produces an immutable audit record containing the timestamp, "
            "applicant identifier, all input feature values, the model version used, the risk "
            "score, the decision, and the full SHAP contribution vector. Audit records are "
            "retained for a minimum of 7 years and are never modified or deleted; corrections are "
            "made by appending a new linked record, never by editing history."
        ),
    },
    {
        "title": "Model Retraining and Versioning",
        "chunk_text": (
            "Risk models are retrained on a quarterly cadence, or sooner if significant feature "
            "drift (Population Stability Index above 0.25) is detected on any input feature. Each "
            "trained model is assigned a version identifier and the artifact is retained on disk "
            "indefinitely so that any historical decision remains reproducible. Only one model "
            "version is active for live scoring at a time."
        ),
    },
    {
        "title": "Manual Review Escalation",
        "chunk_text": (
            "Applications routed to manual review must be actioned by a loan officer within 3 "
            "business days. The officer may approve, decline, or request additional alternative "
            "data. All manual decisions are logged with the same audit requirements as automated "
            "decisions, including the officer's user ID as the acting party."
        ),
    },
    {
        "title": "Synthetic Data Disclosure",
        "chunk_text": (
            "This prototype uses entirely synthetic, artificially generated applicant and policy "
            "data for demonstration purposes. No real applicant records, real personal data, or "
            "production lending policy are used or represented anywhere in this system."
        ),
    },
]
