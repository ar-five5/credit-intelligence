"""Compliance dashboard endpoints — approval/accuracy by protected group, disparate impact,
bias-mitigation comparison, and feature drift. Restricted to compliance/admin roles.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_role
from app.models import User
from app.schemas import (
    DisparateImpactOut, DriftBucketOut, DriftFeatureOut, MitigationVariantOut, RegionalMetricsOut,
)
from app.services import bias, drift

router = APIRouter(prefix="/compliance", tags=["compliance"])
_compliance_only = require_role("compliance", "admin")


#bias-check
@router.get("/approval-by-group", response_model=dict[str, float])
def approval_by_group(db: Session = Depends(get_db), user: User = Depends(_compliance_only)) -> dict[str, float]:
    return bias.approval_rate_by_group(db)


#bias-check
@router.get("/accuracy-by-group", response_model=dict[str, float])
def accuracy_by_group(user: User = Depends(_compliance_only)) -> dict[str, float]:
    return bias.accuracy_by_group()


#bias-check
@router.get("/regional-metrics", response_model=RegionalMetricsOut)
def regional_metrics(user: User = Depends(_compliance_only)) -> RegionalMetricsOut:
    return RegionalMetricsOut(**bias.regional_metrics())


#bias-check
@router.get("/disparate-impact", response_model=DisparateImpactOut)
def disparate_impact(db: Session = Depends(get_db), user: User = Depends(_compliance_only)) -> DisparateImpactOut:
    rates = bias.approval_rate_by_group(db)
    return DisparateImpactOut(**bias.disparate_impact_ratio(rates))


#bias-check
@router.get("/bias-mitigation-comparison", response_model=dict[str, MitigationVariantOut])
def bias_mitigation_comparison(user: User = Depends(_compliance_only)) -> dict[str, MitigationVariantOut]:
    return bias.mitigation_comparison()


#feature-drift
@router.get("/drift", response_model=dict[str, DriftFeatureOut])
def drift_snapshot(db: Session = Depends(get_db), user: User = Depends(_compliance_only)) -> dict[str, DriftFeatureOut]:
    return drift.latest_psi_by_feature(db)


#feature-drift
@router.get("/drift/{feature}/timeseries", response_model=list[DriftBucketOut])
def drift_timeseries(
    feature: str, db: Session = Depends(get_db), user: User = Depends(_compliance_only),
) -> list[DriftBucketOut]:
    return drift.psi_time_series(db, feature)
