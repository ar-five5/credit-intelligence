"""Pydantic request/response models. Extended per-router as endpoints are added."""
from pydantic import BaseModel, Field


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
