"""GET /applicants — lets the Assess screen offer a synthetic-applicant picker instead of
forcing every demo run through manual entry.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import Applicant, User
from app.schemas import ApplicantListResponse, ApplicantOut

router = APIRouter(prefix="/applicants", tags=["applicants"])


#alternative-data-aggregation
@router.get("", response_model=ApplicantListResponse)
def list_applicants(
    region: str | None = None,
    limit: int = Query(25, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ApplicantListResponse:
    query = db.query(Applicant)
    if region:
        query = query.filter(Applicant.region == region)
    total = query.count()
    rows = query.order_by(Applicant.id.asc()).offset(offset).limit(limit).all()
    return ApplicantListResponse(
        total=total,
        applicants=[ApplicantOut.model_validate(r, from_attributes=True) for r in rows],
    )


#alternative-data-aggregation
@router.get("/{applicant_id}", response_model=ApplicantOut)
def get_applicant(
    applicant_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user),
) -> ApplicantOut:
    applicant = db.query(Applicant).filter(Applicant.applicant_id == applicant_id).first()
    if applicant is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Unknown applicant_id: {applicant_id}")
    return ApplicantOut.model_validate(applicant, from_attributes=True)
