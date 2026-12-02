"""Profile registry: CRUD on top of config.json plus the secret store.

The service owns the invariants the UI depends on: unique names, at most one
default profile, secrets kept out of the config document and a failed secret
write never leaving a half-created profile behind.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime

from app.core.errors import AppError
from app.core.paths import AppPaths
from app.repositories.config_store import ConfigDocument, ConfigStore
from app.repositories.secrets import SecretStore, create_secret_store
from app.schemas.profile import (
    AuthKind,
    DeleteProfileResponse,
    Profile,
    ProfileCreate,
    ProfileRecord,
    ProfileSource,
    ProfileUpdate,
)

logger = logging.getLogger(__name__)

PROFILE_NOT_FOUND = "profile_not_found"
PROFILE_NAME_CONFLICT = "profile_name_conflict"
PROFILE_SOURCE_CONFLICT = "profile_source_conflict"
SECRET_REQUIRED = "secret_required"


def _now() -> datetime:
    return datetime.now(UTC)


class RegistryService:
    """Business rules for profiles; the only writer of the config document."""

    def __init__(
        self,
        paths: AppPaths,
        store: ConfigStore | None = None,
        secrets: SecretStore | None = None,
    ) -> None:
        self._store = store if store is not None else ConfigStore(paths)
        self._secrets = secrets if secrets is not None else create_secret_store(paths)

    @property
    def secrets(self) -> SecretStore:
        """Secret store shared by the registry so other services use the same backend."""
        return self._secrets

    def list_profiles(self) -> list[Profile]:
        document = self._store.load()
        return [
            self._to_profile(record, self._has_secret(record.id)) for record in document.profiles
        ]

    def get_profile(self, profile_id: str) -> Profile:
        record = self._find_or_404(self._store.load(), profile_id)
        return self._to_profile(record, self._has_secret(profile_id))

    def create_profile(
        self,
        payload: ProfileCreate,
        *,
        source: ProfileSource = ProfileSource.MANUAL,
        source_id: str | None = None,
    ) -> Profile:
        secret = payload.secret if payload.auth_kind is not AuthKind.NONE else None
        if payload.auth_kind is not AuthKind.NONE and secret is None:
            raise AppError(SECRET_REQUIRED, "选择 api_key/auth_token 时必须提供凭据")
        profile_id = uuid.uuid4().hex
        now = _now()
        record = ProfileRecord(
            id=profile_id,
            name=payload.name,
            base_url=payload.base_url,
            auth_kind=payload.auth_kind,
            model_map=payload.model_map,
            effort=payload.effort,
            model_settings=payload.model_settings,
            extra_env=payload.extra_env,
            source=source,
            source_id=source_id,
            is_default=payload.is_default,
            created_at=now,
            updated_at=now,
        )
        if secret is not None:
            self._secrets.set(profile_id, secret)
        try:
            self._store.mutate(lambda document: self._insert(document, record))
        except Exception:
            if secret is not None:
                self._delete_secret_quietly(profile_id)
            raise
        return self._to_profile(record, secret is not None)

    def update_profile(self, profile_id: str, payload: ProfileUpdate) -> Profile:
        old_secret = self._secrets.get(profile_id)
        changed_secret: dict[str, bool] = {"changed": False}
        updated: dict[str, ProfileRecord] = {}

        def apply(document: ConfigDocument) -> None:
            index = self._index_or_404(document, profile_id)
            record = document.profiles[index]
            record = self._apply_update(
                document, index, record, payload, old_secret, changed_secret
            )
            updated["record"] = record

        try:
            self._store.mutate(apply)
        except Exception:
            if changed_secret["changed"]:
                self._restore_secret(profile_id, old_secret)
            raise
        has_secret = self._has_secret(profile_id)
        return self._to_profile(updated["record"], has_secret)

    def delete_profile(self, profile_id: str) -> DeleteProfileResponse:
        def apply(document: ConfigDocument) -> None:
            index = self._index_or_404(document, profile_id)
            document.profiles.pop(index)

        self._store.mutate(apply)
        self._delete_secret_quietly(profile_id)
        return DeleteProfileResponse(id=profile_id, deleted=True)

    def _insert(self, document: ConfigDocument, record: ProfileRecord) -> None:
        self._ensure_name_available(document, record.name, excluding=record.id)
        if record.source_id is not None:
            self._ensure_source_available(document, record.source_id, excluding=record.id)
        if record.is_default:
            self._clear_other_defaults(document, excluding=record.id)
        document.profiles.append(record)

    def _apply_update(
        self,
        document: ConfigDocument,
        index: int,
        record: ProfileRecord,
        payload: ProfileUpdate,
        old_secret: str | None,
        changed_secret: dict[str, bool],
    ) -> ProfileRecord:
        final_kind = payload.auth_kind if payload.auth_kind is not None else record.auth_kind
        new_secret = old_secret
        secret_action: str | None = None
        secret_to_set: str | None = None

        if payload.auth_kind is AuthKind.NONE:
            new_secret = None
            secret_action = "delete"
        elif payload.secret is not None:
            new_secret = payload.secret
            secret_to_set = payload.secret
            secret_action = "set"
        elif payload.clear_secret:
            if final_kind is not AuthKind.NONE:
                raise AppError(
                    SECRET_REQUIRED,
                    "清除凭据前必须把 auth_kind 改为 none,避免留下不可用的 Profile",
                )
            new_secret = None
            secret_action = "delete"

        if final_kind is not AuthKind.NONE and new_secret is None:
            raise AppError(SECRET_REQUIRED, "该 Profile 需要凭据,请提供 secret")

        if payload.name is not None:
            self._ensure_name_available(document, payload.name, excluding=record.id)

        updates: dict[str, object] = {"updated_at": _now(), "auth_kind": final_kind}
        if payload.name is not None:
            updates["name"] = payload.name
        if payload.base_url is not None:
            updates["base_url"] = payload.base_url
        if payload.model_map is not None:
            updates["model_map"] = payload.model_map
        if payload.effort is not None:
            updates["effort"] = payload.effort
        if payload.model_settings is not None:
            updates["model_settings"] = payload.model_settings
        if payload.extra_env is not None:
            updates["extra_env"] = payload.extra_env
        if payload.is_default is not None:
            updates["is_default"] = payload.is_default
        updated = record.model_copy(update=updates)
        document.profiles[index] = updated

        if payload.is_default:
            self._clear_other_defaults(document, excluding=record.id)

        if secret_action == "set" and secret_to_set is not None and secret_to_set != old_secret:
            self._secrets.set(record.id, secret_to_set)
            changed_secret["changed"] = True
        elif secret_action == "delete" and old_secret is not None:
            self._secrets.delete(record.id)
            changed_secret["changed"] = True
        return updated

    def _restore_secret(self, profile_id: str, old_secret: str | None) -> None:
        try:
            if old_secret is None:
                self._secrets.delete(profile_id)
            else:
                self._secrets.set(profile_id, old_secret)
        except AppError:
            logger.warning("恢复旧凭据失败: %s", profile_id, exc_info=True)

    def _to_profile(self, record: ProfileRecord, has_secret: bool) -> Profile:
        return Profile(**record.model_dump(), has_secret=has_secret)

    def _has_secret(self, profile_id: str) -> bool:
        return self._secrets.get(profile_id) is not None

    def _find_or_404(self, document: ConfigDocument, profile_id: str) -> ProfileRecord:
        return document.profiles[self._index_or_404(document, profile_id)]

    @staticmethod
    def _index_or_404(document: ConfigDocument, profile_id: str) -> int:
        for index, record in enumerate(document.profiles):
            if record.id == profile_id:
                return index
        raise AppError(PROFILE_NOT_FOUND, f"找不到 Profile: {profile_id}", status_code=404)

    @staticmethod
    def _ensure_name_available(document: ConfigDocument, name: str, *, excluding: str) -> None:
        folded = name.strip().casefold()
        for record in document.profiles:
            if record.id != excluding and record.name.strip().casefold() == folded:
                raise AppError(
                    PROFILE_NAME_CONFLICT, f"Profile 名称已存在: {name}", status_code=409
                )

    @staticmethod
    def _ensure_source_available(
        document: ConfigDocument, source_id: str, *, excluding: str
    ) -> None:
        for record in document.profiles:
            if record.id != excluding and record.source_id == source_id:
                raise AppError(
                    PROFILE_SOURCE_CONFLICT,
                    f"该来源已导入过: {source_id}",
                    status_code=409,
                )

    @staticmethod
    def _clear_other_defaults(document: ConfigDocument, *, excluding: str) -> None:
        for index, record in enumerate(document.profiles):
            if record.id != excluding and record.is_default:
                document.profiles[index] = record.model_copy(update={"is_default": False})

    def _delete_secret_quietly(self, profile_id: str) -> None:
        try:
            self._secrets.delete(profile_id)
        except AppError:
            logger.warning("删除凭据失败: %s", profile_id, exc_info=True)
