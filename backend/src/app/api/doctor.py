"""Doctor endpoints.

The probe catalog is what the frontend uses to label a Doctor run before it
starts; the run itself lives on the profile route because it needs a Profile id.
"""

from fastapi import APIRouter, Depends

from app.core.local_auth import require_local_token
from app.schemas.profile import DoctorProbesResponse
from app.services.doctor import probe_catalog

router = APIRouter(
    prefix="/api/doctor",
    tags=["doctor"],
    dependencies=[Depends(require_local_token)],
)


@router.get("/probes")
async def list_doctor_probes() -> DoctorProbesResponse:
    """Return the static probe catalog and whether the SDK is installed."""
    return probe_catalog()
