"""Typed domain models for profiles, CC Switch imports and Doctor reports.

No endpoint or service returns a bare dict: every request/response shape used by
the API lives here so errors and payloads stay reviewable in one place.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

MAX_NAME_LENGTH = 80
MAX_BASE_URL_LENGTH = 2000
MAX_SECRET_LENGTH = 8192
MAX_EXTRA_ENV_ITEMS = 100
MAX_EXTRA_ENV_VALUE_LENGTH = 4096
MAX_MODEL_SETTINGS_ITEMS = 50
MAX_MODEL_SETTINGS_KEYS = 20
MAX_MODEL_VALUE_LENGTH = 200

RESERVED_ENV_PREFIXES = ("ANTHROPIC_", "CLAUDE_")
DEFAULT_TOOL_ID = "claude-code"


def validate_profile_name(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Profile 名称不能为空")
    if len(cleaned) > MAX_NAME_LENGTH:
        raise ValueError(f"Profile 名称不能超过 {MAX_NAME_LENGTH} 个字符")
    if any(character in cleaned for character in "\r\n\t\x00"):
        raise ValueError("Profile 名称不能包含控制字符")
    return cleaned


def validate_secret(value: str) -> str:
    if value == "":
        raise ValueError("凭据不能为空字符串")
    if len(value) > MAX_SECRET_LENGTH:
        raise ValueError(f"凭据不能超过 {MAX_SECRET_LENGTH} 个字符")
    if any(character in value for character in "\r\n\t\x00"):
        raise ValueError("凭据不能包含换行或控制字符")
    try:
        value.encode("ascii")
    except UnicodeEncodeError:
        raise ValueError("凭据必须是 ASCII 可见字符") from None
    return value


def validate_base_url(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("base_url 不能为空字符串")
    if len(cleaned) > MAX_BASE_URL_LENGTH:
        raise ValueError(f"base_url 不能超过 {MAX_BASE_URL_LENGTH} 个字符")
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("base_url 必须是 http(s) 地址")
    if any(character in cleaned for character in "\r\n\t\x00 "):
        raise ValueError("base_url 不能包含空白字符")
    return cleaned


def validate_extra_env(value: dict[str, str]) -> dict[str, str]:
    if len(value) > MAX_EXTRA_ENV_ITEMS:
        raise ValueError(f"extra_env 不能超过 {MAX_EXTRA_ENV_ITEMS} 项")
    cleaned: dict[str, str] = {}
    for key, raw in value.items():
        name = key.strip()
        if not name:
            raise ValueError("extra_env 的变量名不能为空")
        if name != key:
            raise ValueError(f"extra_env 的变量名不能带首尾空白: {key!r}")
        if any(character.isspace() or character in "=" for character in name):
            raise ValueError(f"extra_env 的变量名不合法: {name!r}")
        if name.upper().startswith(RESERVED_ENV_PREFIXES):
            raise ValueError(f"extra_env 不能覆盖保留变量: {name}")
        if len(raw) > MAX_EXTRA_ENV_VALUE_LENGTH:
            raise ValueError(f"extra_env.{name} 不能超过 {MAX_EXTRA_ENV_VALUE_LENGTH} 个字符")
        if "\x00" in raw:
            raise ValueError(f"extra_env.{name} 不能包含 NUL")
        cleaned[name] = raw
    return cleaned


def validate_model_settings(value: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
    if len(value) > MAX_MODEL_SETTINGS_ITEMS:
        raise ValueError(f"model_settings 不能超过 {MAX_MODEL_SETTINGS_ITEMS} 个模型")
    cleaned: dict[str, dict[str, str]] = {}
    for model_id, settings in value.items():
        if not model_id.strip():
            raise ValueError("model_settings 的模型 ID 不能为空")
        if len(settings) > MAX_MODEL_SETTINGS_KEYS:
            raise ValueError(f"model_settings.{model_id} 项过多")
        inner: dict[str, str] = {}
        for key, setting in settings.items():
            if not key.strip():
                raise ValueError(f"model_settings.{model_id} 的键不能为空")
            if "\x00" in setting:
                raise ValueError(f"model_settings.{model_id}.{key} 不能包含 NUL")
            inner[key] = setting
        cleaned[model_id] = inner
    return cleaned


def _validate_model_value(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("模型名不能为空字符串")
    if len(cleaned) > MAX_MODEL_VALUE_LENGTH:
        raise ValueError(f"模型名不能超过 {MAX_MODEL_VALUE_LENGTH} 个字符")
    if any(character in cleaned for character in "\r\n\t\x00"):
        raise ValueError("模型名不能包含控制字符")
    return cleaned


class AuthKind(StrEnum):
    API_KEY = "api_key"
    AUTH_TOKEN = "auth_token"
    NONE = "none"


class EffortLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    XHIGH = "xhigh"
    MAX = "max"


class ProfileSource(StrEnum):
    MANUAL = "manual"
    NATIVE = "native"
    CC_SWITCH = "ccswitch"


class DoctorCheckStatus(StrEnum):
    PASS = "pass"
    FAIL = "fail"


class ErrorInfo(BaseModel):
    code: str
    message: str


class ModelMap(BaseModel):
    """Anthropic model slots accepted by Claude Code."""

    model_config = ConfigDict(extra="forbid")

    main: str | None = None
    opus: str | None = None
    sonnet: str | None = None
    haiku: str | None = None
    fable: str | None = None
    small_fast: str | None = None
    subagent: str | None = None

    @field_validator("*")
    @classmethod
    def _check_model(cls, value: str | None) -> str | None:
        return _validate_model_value(value)


class ProfileRecord(BaseModel):
    """The persisted shape of a profile (never contains a secret)."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    tool_id: str = Field(default=DEFAULT_TOOL_ID, min_length=1)
    name: str
    base_url: str | None = None
    auth_kind: AuthKind
    model_map: ModelMap = Field(default_factory=ModelMap)
    effort: EffortLevel | None = None
    model_settings: dict[str, dict[str, str]] = Field(default_factory=dict)
    extra_env: dict[str, str] = Field(default_factory=dict)
    source: ProfileSource = ProfileSource.MANUAL
    source_id: str | None = None
    is_default: bool = False
    created_at: datetime
    updated_at: datetime

    @field_validator("name")
    @classmethod
    def _check_name(cls, value: str) -> str:
        return validate_profile_name(value)

    @field_validator("base_url")
    @classmethod
    def _check_base_url(cls, value: str | None) -> str | None:
        return validate_base_url(value)

    @field_validator("extra_env")
    @classmethod
    def _check_extra_env(cls, value: dict[str, str]) -> dict[str, str]:
        return validate_extra_env(value)

    @field_validator("model_settings")
    @classmethod
    def _check_model_settings(cls, value: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
        return validate_model_settings(value)

    @field_validator("created_at", "updated_at")
    @classmethod
    def _check_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.tzinfo.utcoffset(value) is None:
            raise ValueError("时间必须带时区")
        return value


class Profile(ProfileRecord):
    """API representation; the secret itself is never serialized."""

    has_secret: bool = False


class ProfileCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    base_url: str | None = None
    auth_kind: AuthKind = AuthKind.NONE
    secret: str | None = Field(default=None, repr=False)
    model_map: ModelMap = Field(default_factory=ModelMap)
    effort: EffortLevel | None = None
    model_settings: dict[str, dict[str, str]] = Field(default_factory=dict)
    extra_env: dict[str, str] = Field(default_factory=dict)
    is_default: bool = False

    @field_validator("name")
    @classmethod
    def _check_name(cls, value: str) -> str:
        return validate_profile_name(value)

    @field_validator("base_url")
    @classmethod
    def _check_base_url(cls, value: str | None) -> str | None:
        return validate_base_url(value)

    @field_validator("secret")
    @classmethod
    def _check_secret(cls, value: str | None) -> str | None:
        return None if value is None else validate_secret(value)

    @field_validator("extra_env")
    @classmethod
    def _check_extra_env(cls, value: dict[str, str]) -> dict[str, str]:
        return validate_extra_env(value)

    @field_validator("model_settings")
    @classmethod
    def _check_model_settings(cls, value: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
        return validate_model_settings(value)

    @model_validator(mode="after")
    def _check_secret_kind(self) -> ProfileCreate:
        if self.auth_kind is AuthKind.NONE and self.secret is not None:
            raise ValueError("auth_kind=none 时不能提供 secret")
        return self


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    base_url: str | None = None
    auth_kind: AuthKind | None = None
    secret: str | None = Field(default=None, repr=False)
    clear_secret: bool = False
    model_map: ModelMap | None = None
    effort: EffortLevel | None = None
    model_settings: dict[str, dict[str, str]] | None = None
    extra_env: dict[str, str] | None = None
    is_default: bool | None = None

    @field_validator("name")
    @classmethod
    def _check_name(cls, value: str | None) -> str | None:
        return None if value is None else validate_profile_name(value)

    @field_validator("base_url")
    @classmethod
    def _check_base_url(cls, value: str | None) -> str | None:
        return validate_base_url(value)

    @field_validator("secret")
    @classmethod
    def _check_secret(cls, value: str | None) -> str | None:
        return None if value is None else validate_secret(value)

    @field_validator("extra_env")
    @classmethod
    def _check_extra_env(cls, value: dict[str, str] | None) -> dict[str, str] | None:
        return None if value is None else validate_extra_env(value)

    @field_validator("model_settings")
    @classmethod
    def _check_model_settings(
        cls, value: dict[str, dict[str, str]] | None
    ) -> dict[str, dict[str, str]] | None:
        return None if value is None else validate_model_settings(value)

    @model_validator(mode="after")
    def _check_secret_flags(self) -> ProfileUpdate:
        if self.secret is not None and self.clear_secret:
            raise ValueError("secret 与 clear_secret 不能同时提供")
        if self.auth_kind is AuthKind.NONE and self.secret is not None:
            raise ValueError("auth_kind=none 时不能提供 secret")
        return self


class DeleteProfileResponse(BaseModel):
    id: str
    deleted: bool


class CcSwitchCandidate(BaseModel):
    """A read-only view of one CC Switch provider; never carries the secret."""

    source_id: str
    name: str
    base_url: str | None = None
    auth_kinds: list[AuthKind] = Field(default_factory=list)
    model_map: ModelMap = Field(default_factory=ModelMap)
    effort: EffortLevel | None = None
    model_settings: dict[str, dict[str, str]] = Field(default_factory=dict)
    extra_env: dict[str, str] = Field(default_factory=dict)
    already_imported: bool = False


class CcSwitchPreview(BaseModel):
    db_path: str
    candidates: list[CcSwitchCandidate] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class CcSwitchImportSelection(BaseModel):
    source_id: str = Field(min_length=1)
    auth_kind: AuthKind | None = None
    name: str | None = None

    @field_validator("name")
    @classmethod
    def _check_name(cls, value: str | None) -> str | None:
        return None if value is None else validate_profile_name(value)


class CcSwitchImportRequest(BaseModel):
    selections: list[CcSwitchImportSelection] = Field(min_length=1)

    @field_validator("selections")
    @classmethod
    def _check_unique(cls, value: list[CcSwitchImportSelection]) -> list[CcSwitchImportSelection]:
        seen: set[str] = set()
        for selection in value:
            if selection.source_id in seen:
                raise ValueError(f"重复选择同一 provider: {selection.source_id}")
            seen.add(selection.source_id)
        return value


class CcSwitchImportResult(BaseModel):
    created: list[Profile] = Field(default_factory=list)
    skipped: list[str] = Field(default_factory=list)
    errors: list[ErrorInfo] = Field(default_factory=list)


class DoctorCheck(BaseModel):
    name: str
    status: DoctorCheckStatus
    detail: str | None = None
    latency_ms: int = Field(default=0, ge=0)


class DoctorReport(BaseModel):
    profile_id: str
    checks: list[DoctorCheck] = Field(default_factory=list)
    overall: DoctorCheckStatus = DoctorCheckStatus.FAIL
    error: ErrorInfo | None = None
    started_at: datetime
    finished_at: datetime
    model_requests: int = Field(default=0, ge=0)


class DoctorProbeInfo(BaseModel):
    name: str
    label: str
    description: str
    requires_credentials: bool


class DoctorProbesResponse(BaseModel):
    probes: list[DoctorProbeInfo] = Field(default_factory=list)
    sdk_available: bool
    sdk_version: str | None = None
