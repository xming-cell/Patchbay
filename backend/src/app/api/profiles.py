"""HTTP surface for profile CRUD and CC Switch import."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.local_auth import require_local_token
from app.core.paths import resolve_app_paths
from app.schemas.profile import (
    CcSwitchImportRequest,
    CcSwitchImportResult,
    CcSwitchPreview,
    DeleteProfileResponse,
    DoctorReport,
    Profile,
    ProfileCreate,
    ProfileUpdate,
)
from app.services.cc_switch import CcSwitchService
from app.services.doctor import DoctorService
from app.services.registry import RegistryService

router = APIRouter(
    prefix="/api/profiles",
    tags=["profiles"],
    dependencies=[Depends(require_local_token)],
)


def get_registry() -> RegistryService:
    return RegistryService(resolve_app_paths())


def get_cc_switch_service(
    registry: Annotated[RegistryService, Depends(get_registry)],
) -> CcSwitchService:
    return CcSwitchService(registry)


def get_doctor_service(
    registry: Annotated[RegistryService, Depends(get_registry)],
) -> DoctorService:
    return DoctorService(resolve_app_paths(), registry)


@router.get("", response_model=list[Profile])
async def list_profiles(
    service: Annotated[RegistryService, Depends(get_registry)],
) -> list[Profile]:
    return service.list_profiles()


@router.post("", response_model=Profile, status_code=status.HTTP_201_CREATED)
async def create_profile(
    payload: ProfileCreate,
    service: Annotated[RegistryService, Depends(get_registry)],
) -> Profile:
    return service.create_profile(payload)


@router.patch("/{profile_id}", response_model=Profile)
async def update_profile(
    profile_id: str,
    payload: ProfileUpdate,
    service: Annotated[RegistryService, Depends(get_registry)],
) -> Profile:
    return service.update_profile(profile_id, payload)


@router.delete("/{profile_id}", response_model=DeleteProfileResponse)
async def delete_profile(
    profile_id: str,
    service: Annotated[RegistryService, Depends(get_registry)],
) -> DeleteProfileResponse:
    return service.delete_profile(profile_id)


@router.post("/import/cc-switch/preview", response_model=CcSwitchPreview)
async def preview_cc_switch_import(
    service: Annotated[CcSwitchService, Depends(get_cc_switch_service)],
) -> CcSwitchPreview:
    return service.preview()


@router.post("/import/cc-switch", response_model=CcSwitchImportResult)
async def import_cc_switch(
    payload: CcSwitchImportRequest,
    service: Annotated[CcSwitchService, Depends(get_cc_switch_service)],
) -> CcSwitchImportResult:
    return service.import_selected(payload)


@router.post("/{profile_id}/test", response_model=DoctorReport)
async def test_profile(
    profile_id: str,
    service: Annotated[DoctorService, Depends(get_doctor_service)],
) -> DoctorReport:
    return await service.run(profile_id)
