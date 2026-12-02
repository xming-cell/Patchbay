"""Read-only import of CC Switch providers into Patchbay profiles.

CC Switch keeps its providers in a local SQLite database. We never write that
database: it is opened in read-only URI mode, settings are mapped to profiles,
and secrets are copied into the Patchbay secret store (never into config.json).
"""

from __future__ import annotations

import json
import os
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

from app.core.config import settings
from app.core.errors import AppError
from app.schemas.profile import (
    AuthKind,
    CcSwitchCandidate,
    CcSwitchImportRequest,
    CcSwitchImportResult,
    CcSwitchPreview,
    EffortLevel,
    ErrorInfo,
    ModelMap,
    ProfileCreate,
    ProfileSource,
    validate_base_url,
    validate_extra_env,
    validate_model_settings,
    validate_profile_name,
)
from app.services.registry import RegistryService

CC_SWITCH_DB_ENV = "PATCHBAY_CC_SWITCH_DB"
DB_MISSING = "cc_switch_db_missing"
DB_UNREADABLE = "cc_switch_db_unreadable"
SCHEMA_UNSUPPORTED = "cc_switch_schema_unsupported"
SOURCE_NOT_FOUND = "cc_switch_source_not_found"
AUTH_KIND_REQUIRED = "cc_switch_auth_kind_required"
AUTH_KIND_UNAVAILABLE = "cc_switch_auth_kind_unavailable"

REQUIRED_COLUMNS = ("id", "name", "settings_config", "app_type")

CONSUMED_ENV_KEYS = {
    "ANTHROPIC_BASE_URL",
    "ANTHROPIC_AUTH_TOKEN",
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_MODEL",
    "ANTHROPIC_DEFAULT_OPUS_MODEL",
    "ANTHROPIC_DEFAULT_SONNET_MODEL",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL",
    "ANTHROPIC_DEFAULT_FABLE_MODEL",
    "ANTHROPIC_SMALL_FAST_MODEL",
    "ANTHROPIC_DEFAULT_SUBAGENT_MODEL",
    "CLAUDE_CODE_EFFORT_LEVEL",
}


def resolve_cc_switch_db() -> Path:
    override = os.environ.get(CC_SWITCH_DB_ENV) or settings.cc_switch_db
    if override:
        return Path(override).expanduser()
    return Path.home() / ".cc-switch" / "cc-switch.db"


def _clean_text(value: object, *, limit: int = 200) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    if not cleaned or len(cleaned) > limit:
        return None
    if any(character in cleaned for character in "\r\n\t\x00"):
        return None
    return cleaned


def _env_value(env: dict[str, object], key: str) -> str | None:
    return _clean_text(env.get(key))


def _parse_effort(value: object) -> EffortLevel | None:
    text = _clean_text(value, limit=20)
    if text is None:
        return None
    try:
        return EffortLevel(text.lower())
    except ValueError:
        return None


def _parse_model_settings(value: object) -> dict[str, dict[str, str]]:
    if not isinstance(value, dict):
        return {}
    cleaned: dict[str, dict[str, str]] = {}
    for model_id, inner in value.items():
        if not isinstance(model_id, str) or not isinstance(inner, dict):
            continue
        settings: dict[str, str] = {}
        for key, setting in inner.items():
            if not isinstance(key, str) or not isinstance(setting, str):
                continue
            settings[key] = setting
        if settings:
            cleaned[model_id] = settings
    try:
        return validate_model_settings(cleaned)
    except ValueError:
        return {}


@dataclass
class _Provider:
    source_id: str
    name: str
    candidate: CcSwitchCandidate
    secrets: dict[AuthKind, str] = field(default_factory=dict)


def _map_model_map(env: dict[str, object], warnings: list[str]) -> ModelMap:
    slots = {
        "main": env.get("ANTHROPIC_MODEL"),
        "opus": env.get("ANTHROPIC_DEFAULT_OPUS_MODEL"),
        "sonnet": env.get("ANTHROPIC_DEFAULT_SONNET_MODEL"),
        "haiku": env.get("ANTHROPIC_DEFAULT_HAIKU_MODEL"),
        "fable": env.get("ANTHROPIC_DEFAULT_FABLE_MODEL"),
        "small_fast": env.get("ANTHROPIC_SMALL_FAST_MODEL"),
        "subagent": env.get("ANTHROPIC_DEFAULT_SUBAGENT_MODEL"),
    }
    values: dict[str, str] = {}
    for slot, raw in slots.items():
        cleaned = _clean_text(raw)
        if raw is None:
            continue
        if cleaned is None:
            warnings.append(f"忽略非法模型名: {slot}")
            continue
        values[slot] = cleaned
    try:
        return ModelMap.model_validate(values)
    except ValueError:
        warnings.append("模型映射包含非法值,已忽略")
        return ModelMap()


def _parse_provider(row: tuple[object, ...], warnings: list[str]) -> _Provider | None:
    source_id = _clean_text(row[0], limit=200)
    raw_settings = row[2]
    if source_id is None:
        warnings.append("跳过缺少 id 的 provider")
        return None
    if not isinstance(raw_settings, str) or not raw_settings.strip():
        warnings.append(f"跳过缺少 settings_config 的 provider: {source_id}")
        return None
    try:
        parsed = json.loads(raw_settings)
    except json.JSONDecodeError:
        warnings.append(f"跳过 settings_config 不是合法 JSON 的 provider: {source_id}")
        return None
    if not isinstance(parsed, dict):
        warnings.append(f"跳过 settings_config 不是对象的 provider: {source_id}")
        return None

    name = _clean_text(row[1], limit=80) or f"CC Switch {source_id[:8]}"
    env_raw = parsed.get("env")
    env: dict[str, object] = env_raw if isinstance(env_raw, dict) else {}

    base_url: str | None = None
    raw_base_url = env.get("ANTHROPIC_BASE_URL")
    if raw_base_url is not None:
        try:
            base_url = validate_base_url(_clean_text(raw_base_url, limit=2000))
        except ValueError:
            warnings.append(f"provider {source_id} 的 base_url 非法,已忽略")
            base_url = None

    secrets: dict[AuthKind, str] = {}
    token = _clean_text(env.get("ANTHROPIC_AUTH_TOKEN"), limit=8192)
    api_key = _clean_text(env.get("ANTHROPIC_API_KEY"), limit=8192)
    if token is not None:
        secrets[AuthKind.AUTH_TOKEN] = token
    if api_key is not None:
        secrets[AuthKind.API_KEY] = api_key
    if len(secrets) == 2:
        warnings.append(f"provider {source_id} 同时提供 Token 与 API key,导入时需要二选一")

    effort = _parse_effort(env.get("CLAUDE_CODE_EFFORT_LEVEL")) or _parse_effort(
        parsed.get("effortLevel")
    )
    if effort is None and (
        env.get("CLAUDE_CODE_EFFORT_LEVEL") is not None or parsed.get("effortLevel") is not None
    ):
        warnings.append(f"provider {source_id} 的 effort 无法识别,已忽略")

    extra_env_raw: dict[str, str] = {}
    for key, value in env.items():
        upper = key.upper()
        if upper in CONSUMED_ENV_KEYS or upper.startswith(("ANTHROPIC_", "CLAUDE_")):
            continue
        if not isinstance(value, str):
            continue
        extra_env_raw[key] = value
    try:
        extra_env = validate_extra_env(extra_env_raw)
    except ValueError:
        warnings.append(f"provider {source_id} 的额外环境变量非法,已忽略")
        extra_env = {}

    candidate = CcSwitchCandidate(
        source_id=source_id,
        name=name,
        base_url=base_url,
        auth_kinds=list(secrets.keys()),
        model_map=_map_model_map(env, warnings),
        effort=effort,
        model_settings=_parse_model_settings(parsed.get("modelSettings")),
        extra_env=extra_env,
        already_imported=False,
    )
    return _Provider(source_id=source_id, name=name, candidate=candidate, secrets=secrets)


class CcSwitchService:
    """Preview and import CC Switch providers without touching their database."""

    def __init__(self, registry: RegistryService, db_path: Path | None = None) -> None:
        self._registry = registry
        self._db_path = db_path

    @property
    def db_path(self) -> Path:
        return self._db_path if self._db_path is not None else resolve_cc_switch_db()

    def _connect(self) -> sqlite3.Connection:
        path = self.db_path
        if not path.exists():
            raise AppError(DB_MISSING, f"找不到 CC Switch 数据库: {path}", status_code=400)
        try:
            return sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, timeout=5)
        except sqlite3.Error as error:
            raise AppError(
                DB_UNREADABLE, f"无法只读打开 CC Switch 数据库: {error}", status_code=400
            ) from error

    def _load_providers(self) -> tuple[list[_Provider], list[str]]:
        warnings: list[str] = []
        try:
            connection = self._connect()
        except AppError:
            raise
        try:
            connection.row_factory = sqlite3.Row
            tables = {
                str(row["name"])
                for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
            }
            if "providers" not in tables:
                raise AppError(
                    SCHEMA_UNSUPPORTED,
                    "CC Switch 数据库缺少 providers 表,可能版本不兼容",
                    status_code=400,
                )
            columns = {
                str(row["name"]) for row in connection.execute("PRAGMA table_info(providers)")
            }
            missing = [column for column in REQUIRED_COLUMNS if column not in columns]
            if missing:
                raise AppError(
                    SCHEMA_UNSUPPORTED,
                    f"CC Switch providers 表缺少字段: {', '.join(missing)}",
                    status_code=400,
                )
            rows = connection.execute(
                "SELECT id, name, settings_config FROM providers "
                "WHERE app_type = 'claude' ORDER BY id"
            ).fetchall()
        except sqlite3.Error as error:
            raise AppError(
                DB_UNREADABLE, f"读取 CC Switch 数据库失败: {error}", status_code=400
            ) from error
        finally:
            connection.close()

        imported = {
            profile.source_id
            for profile in self._registry.list_profiles()
            if profile.source == ProfileSource.CC_SWITCH and profile.source_id is not None
        }
        providers: list[_Provider] = []
        for row in rows:
            provider = _parse_provider((row["id"], row["name"], row["settings_config"]), warnings)
            if provider is None:
                continue
            provider.candidate.already_imported = provider.source_id in imported
            providers.append(provider)
        return providers, warnings

    def preview(self) -> CcSwitchPreview:
        providers, warnings = self._load_providers()
        return CcSwitchPreview(
            db_path=str(self.db_path),
            candidates=[provider.candidate for provider in providers],
            warnings=warnings,
        )

    def import_selected(self, request: CcSwitchImportRequest) -> CcSwitchImportResult:
        providers, _warnings = self._load_providers()
        by_id = {provider.source_id: provider for provider in providers}
        result = CcSwitchImportResult(skipped=[], errors=[], created=[])
        for selection in request.selections:
            provider = by_id.get(selection.source_id)
            if provider is None:
                result.errors.append(
                    ErrorInfo(
                        code=SOURCE_NOT_FOUND, message=f"找不到 provider: {selection.source_id}"
                    )
                )
                continue
            if provider.candidate.already_imported:
                result.skipped.append(selection.source_id)
                continue
            auth_kind = self._choose_auth_kind(provider, selection.auth_kind, result)
            if auth_kind is None:
                continue
            name = selection.name or provider.name
            try:
                name = validate_profile_name(name)
            except ValueError:
                result.errors.append(
                    ErrorInfo(
                        code="validation_error", message=f"Profile 名称不合法: {provider.name}"
                    )
                )
                continue
            secret: str | None = None
            if auth_kind is not AuthKind.NONE:
                secret = provider.secrets.get(auth_kind)
                if secret is None:
                    result.errors.append(
                        ErrorInfo(
                            code=AUTH_KIND_UNAVAILABLE,
                            message=f"provider {provider.source_id} 缺少所选鉴权方式的凭据",
                        )
                    )
                    continue
            try:
                payload = ProfileCreate(
                    name=name,
                    base_url=provider.candidate.base_url,
                    auth_kind=auth_kind,
                    secret=secret,
                    model_map=provider.candidate.model_map,
                    effort=provider.candidate.effort,
                    model_settings=provider.candidate.model_settings,
                    extra_env=provider.candidate.extra_env,
                    is_default=False,
                )
                profile = self._registry.create_profile(
                    payload, source=ProfileSource.CC_SWITCH, source_id=provider.source_id
                )
            except ValueError as error:
                result.errors.append(
                    ErrorInfo(code="validation_error", message=f"provider 数据不合法: {error}")
                )
                continue
            except AppError as error:
                result.errors.append(ErrorInfo(code=error.code, message=error.message))
                continue
            result.created.append(profile)
            provider.candidate.already_imported = True
        return result

    @staticmethod
    def _choose_auth_kind(
        provider: _Provider,
        requested: AuthKind | None,
        result: CcSwitchImportResult,
    ) -> AuthKind | None:
        available = list(provider.secrets.keys())
        if requested is not None:
            if requested is not AuthKind.NONE and requested not in provider.secrets:
                result.errors.append(
                    ErrorInfo(
                        code=AUTH_KIND_UNAVAILABLE,
                        message=f"provider {provider.source_id} 没有 {requested.value} 凭据",
                    )
                )
                return None
            return requested
        if len(available) > 1:
            result.errors.append(
                ErrorInfo(
                    code=AUTH_KIND_REQUIRED,
                    message=f"provider {provider.source_id} 同时有两种凭据,请指定 auth_kind",
                )
            )
            return None
        if not available:
            return AuthKind.NONE
        return available[0]
