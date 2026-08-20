"""Pydantic request/response models. Extended per-router as endpoints are added."""
from pydantic import BaseModel, Field, model_validator


class HealthResponse(BaseModel):
    status: str
    environment: str
    vector_backend: str


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    role: str


class ManualFeatures(BaseModel):
    """Field names must exactly match app.ml.features.FEATURE_COLUMNS."""
    mobile_recharge_freq: float = Field(ge=0, le=15)
    mobile_recharge_regularity: float = Field(ge=0, le=1)
    utility_bill_timeliness: float = Field(ge=0, le=1)
    upi_txn_count: int = Field(ge=0, le=300)
    upi_txn_variance: float = Field(ge=0, le=1)
    rent_payment_consistency: float = Field(ge=0, le=1)
    device_app_tenure_months: int = Field(ge=0, le=60)


class ScoreRequest(BaseModel):
    applicant_id: str | None = None
    features: ManualFeatures | None = None
    region: str | None = None  # only used for manual entry with no applicant_id

    @model_validator(mode="after")
    def _region_required_for_manual_entry(self) -> "ScoreRequest":
        """Manual entry (features given, no applicant_id) has no applicant record to source a
        region from — without this, protected_group would silently fall back to "unknown" and
        leak a fifth, spurious group into the live disparate-impact calculation."""
        if self.applicant_id is None and self.features is not None and self.region is None:
            raise ValueError("region is required when scoring manually entered features")
        return self


class ContributionOut(BaseModel):
    feature: str
    value: float
    contribution: float


class ScoreResponse(BaseModel):
    applicant_id: str
    model_version: str
    risk_score: float
    decision: str
    base_value: float
    contributions: list[ContributionOut]
    nl_summary: str
    audit_id: int
    created_at: str


class AuditRecordSummary(BaseModel):
    id: int
    applicant_id: str
    created_at: str
    model_version: str
    risk_score: float
    decision: str
    protected_group: str


class AuditListResponse(BaseModel):
    total: int
    records: list[AuditRecordSummary]


class AuditRecordDetail(AuditRecordSummary):
    actor_user_id: int
    feature_values: dict
    base_value: float
    contributions: list[ContributionOut]
    nl_summary: str
    prev_hash: str
    record_hash: str


class ReExplainResponse(BaseModel):
    audit_id: int
    stored: AuditRecordDetail
    recomputed_risk_score: float
    recomputed_base_value: float
    recomputed_contributions: list[ContributionOut]
    recomputed_nl_summary: str
    matches_stored_record: bool


class VerifyChainResponse(BaseModel):
    valid: bool
    broken_at_id: int | None
    reason: str | None
    records_checked: int


class DisparateImpactOut(BaseModel):
    ratio: float | None
    passes_four_fifths_rule: bool | None


class RegionalMetricsOut(BaseModel):
    approval_rate_by_group: dict[str, float]
    accuracy_by_group: dict[str, float]
    default_recall_by_group: dict[str, float]
    false_rejection_rate_by_group: dict[str, float]


class MitigationVariantOut(BaseModel):
    approval_rate_by_group: dict[str, float]
    disparate_impact: DisparateImpactOut
    features_used: list[str]


class DriftFeatureOut(BaseModel):
    psi: float
    severity: str
    n: int


class DriftBucketOut(BaseModel):
    period_start: str
    period_end: str
    psi: float
    severity: str
    n: int


class AssistantQueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class AssistantSourceOut(BaseModel):
    title: str
    chunk_id: int
    similarity: float


class AssistantQueryResponse(BaseModel):
    answer: str
    sources: list[AssistantSourceOut]


class ApplicantOut(BaseModel):
    applicant_id: str
    region: str
    mobile_recharge_freq: float
    mobile_recharge_regularity: float
    utility_bill_timeliness: float
    upi_txn_count: int
    upi_txn_variance: float
    rent_payment_consistency: float
    device_app_tenure_months: int
    is_synthetic: bool


class ApplicantListResponse(BaseModel):
    total: int
    applicants: list[ApplicantOut]


class ModelVersionOut(BaseModel):
    version: str
    trained_at: str
    feature_list: list[str]
    metrics: dict
    is_active: bool
