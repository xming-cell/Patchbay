"""Environment resolution for launching Claude Code with one Profile.

The parent process may already export ANTHROPIC_* or CLAUDE_* variables (an
inherited AI setup). Resolution strips all of them first so a Profile is the
only source of truth, then injects exactly one credential variable.
"""

from __future__ import annotations

from collections.abc import Mapping

from pydantic import BaseModel, Field

from app.core.errors import AppError
from app.core.paths import AppPaths
from app.repositories.secrets import SecretStore, create_secret_store
from app.schemas.profile import AuthKind, EffortLevel, Profile

NO_CREDENTIALS = "no_credentials"

RESERVED_PREFIXES = ("ANTHROPIC_", "CLAUDE_")

MODEL_ENV_KEYS = {
    "opus": "ANTHROPIC_DEFAULT_OPUS_MODEL",
    "sonnet": "ANTHROPIC_DEFAULT_SONNET_MODEL",
    "haiku": "ANTHROPIC_DEFAULT_HAIKU_MODEL",
    "fable": "ANTHROPIC_DEFAULT_FABLE_MODEL",
    "small_fast": "ANTHROPIC_SMALL_FAST_MODEL",
    "subagent": "CLAUDE_CODE_SUBAGENT_MODEL",
}


class ResolvedConfig(BaseModel):
    tool_id: str
    profile_id: str
    base_url: str | None = None
    model: str | None = None
    effort: EffortLevel | None = None
    config_dir: str
    env: dict[str, str] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


def clean_inherited_environment(base: Mapping[str, str]) -> dict[str, str]:
    """Drop every Anthropic/Claude variable inherited from the parent process."""

    cleaned: dict[str, str] = {}
    for key, value in base.items():
        if key.upper().startswith(RESERVED_PREFIXES):
            continue
        cleaned[key] = value
    return cleaned


class ResolverService:
    """Turn a stored Profile into the env Claude Code will run with."""

    def __init__(self, paths: AppPaths, secrets: SecretStore | None = None) -> None:
        self._paths = paths
        self._secrets = secrets if secrets is not None else create_secret_store(paths)

    def resolve(self, profile: Profile) -> ResolvedConfig:
        warnings: list[str] = []
        env: dict[str, str] = {}

        if profile.base_url:
            env["ANTHROPIC_BASE_URL"] = profile.base_url
        else:
            warnings.append("Profile 未设置 base_url,沿用 Claude Code 默认地址")

        env["CLAUDE_CONFIG_DIR"] = str(self._paths.claude_dir)

        if profile.auth_kind is AuthKind.API_KEY:
            env["ANTHROPIC_API_KEY"] = self._require_secret(profile)
        elif profile.auth_kind is AuthKind.AUTH_TOKEN:
            env["ANTHROPIC_AUTH_TOKEN"] = self._require_secret(profile)
        else:
            warnings.append("Profile 使用 auth_kind=none,未注入任何鉴权变量")

        if profile.model_map.main:
            env["ANTHROPIC_MODEL"] = profile.model_map.main
        else:
            warnings.append("Profile 未设置主模型,沿用 Claude Code 默认模型")
        model_map = profile.model_map.model_dump()
        for slot, env_key in MODEL_ENV_KEYS.items():
            value = model_map.get(slot)
            if value:
                env[env_key] = value

        if profile.effort is not None:
            env["CLAUDE_CODE_EFFORT_LEVEL"] = profile.effort.value
        else:
            warnings.append("Profile 未设置 effort,沿用 Claude Code 默认值")

        env.update(profile.extra_env)
        return ResolvedConfig(
            tool_id=profile.tool_id,
            profile_id=profile.id,
            base_url=profile.base_url,
            model=profile.model_map.main,
            effort=profile.effort,
            config_dir=str(self._paths.claude_dir),
            env=env,
            warnings=warnings,
        )

    def build_environment(
        self, profile: Profile, base: Mapping[str, str] | None = None
    ) -> dict[str, str]:
        resolved = self.resolve(profile)
        environment = clean_inherited_environment(base if base is not None else {})
        environment.update(resolved.env)
        return environment

    def _require_secret(self, profile: Profile) -> str:
        secret = self._secrets.get(profile.id)
        if not secret:
            raise AppError(
                NO_CREDENTIALS,
                f"Profile {profile.name} 没有可用的凭据,请先保存 secret",
                status_code=400,
            )
        return secret
