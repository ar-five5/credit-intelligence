"""GET /model/versions — model version history, restricted to the compliance/admin audience."""
from fastapi import APIRouter, Depends

from app.deps import require_role
from app.ml.model_registry import list_versions
from app.models import User
from app.schemas import ModelVersionOut

router = APIRouter(prefix="/model", tags=["model"])
_compliance_only = require_role("compliance", "admin")


#model-versioning
@router.get("/versions", response_model=list[ModelVersionOut])
def get_model_versions(user: User = Depends(_compliance_only)) -> list[ModelVersionOut]:
    return [
        ModelVersionOut(
            version=m["version"], trained_at=m["trained_at"], feature_list=m["feature_list"],
            metrics=m["metrics"], is_active=m["is_active"],
        )
        for m in list_versions()
    ]
