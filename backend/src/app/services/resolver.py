"""Environment resolution for launching Claude Code with one Profile.

The parent process may already export ANTHROPIC_* or CLAUDE_* variables (an
inherited AI setup) plus unrelated secrets. Resolution therefore keeps only an
explicit OS/runtime whitelist from the inherited environment, blanks everything
else, and then injects the Profile's own variables so the Profile is the only
source of truth for AI configuration.
"""

from __future__ import annotations

import os
from collections.abc import Mapping

from pydantic import BaseModel, Field

from app.core.errors import AppError
from app.core.paths import AppPaths
from app.repositories.secrets import SecretStore, create_secret_store
from app.schemas.profile import AuthKind, EffortLevel, Profile

NO_CREDENTIALS = "no_credentials"

INHERITED_ENV_WHITELIST = frozenset(
    {
        "PATH",
        "HOME",
        "USERPROFILE",
        "HOMEDRIVE",
        "HOMEPATH",
        "SYSTEMROOT",
        "SYSTEMDRIVE",
        "WINDIR",
        "COMSPEC",
        "PATHEXT",
        "OS",
        "TEMP",
        "TMP",
        "TMPDIR",
        "APPDATA",
        "LOCALAPPDATA",
        "PROGRAMDATA",
        "PROGRAMFILES",
        "PROGRAMFILES(X86)",
        "PUBLIC",
        "ALLUSERSPROFILE",
        "LANG",
        "LC_ALL",
        "LC_CTYPE",
        "LANGUAGE",
        "TZ",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "NO_PROXY",
        "ALL_PROXY",
        "SSL_CERT_FILE",
        "SSL_CERT_DIR",
        "REQUESTS_CA_BUNDLE",
        "CURL_CA_BUNDLE",
        "NODE_EXTRA_CA_CERTS",
    }
)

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
    """Keep only the OS/runtime whitelist; blank every other inherited value.

    The SDK merges `os.environ` itself and always passes its own entries, so an
    inherited secret cannot be removed from the mapping. Writing an empty string
    for non-whitelisted names is the only way to make the original value
    invisible to the child process.
    """

    cleaned: dict[str, str] = {}
    for key, value in base.items():
        cleaned[key] = value if key.upper() in INHERITED_ENV_WHITELIST else ""
    return cleaned


class ResolverService:
    """Turn a stored Profile into the env Claude Code will run with."""

    def __init__(self, paths: AppPaths, secrets: SecretStore | None = None) -> None:
        self._paths = paths
        self._secrets = secrets if secrets is not None else create_secret_store(paths)

    def resolve(
        self,
        profile: Profile,
        *,
        model: str | None = None,
        effort: EffortLevel | None = None,
    ) -> ResolvedConfig:
        warnings: list[str] = []
        env: dict[str, str] = {}
        effective_model = model if model is not None else profile.model_map.main
        effective_effort = effort if effort is not None else profile.effort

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

        if effective_model:
            env["ANTHROPIC_MODEL"] = effective_model
        else:
            warnings.append("Profile 未设置主模型,沿用 Claude Code 默认模型")
        model_map = profile.model_map.model_dump()
        for slot, env_key in MODEL_ENV_KEYS.items():
            value = model_map.get(slot)
            if value:
                env[env_key] = value

        if effective_effort is not None:
            env["CLAUDE_CODE_EFFORT_LEVEL"] = effective_effort.value
        else:
            warnings.append("Profile 未设置 effort,沿用 Claude Code 默认值")

        env.update(profile.extra_env)
        # Per-session overrides are authoritative even if extra_env repeats these keys.
        if effective_model:
            env["ANTHROPIC_MODEL"] = effective_model
        else:
            env.pop("ANTHROPIC_MODEL", None)
        if effective_effort is not None:
            env["CLAUDE_CODE_EFFORT_LEVEL"] = effective_effort.value
        else:
            env.pop("CLAUDE_CODE_EFFORT_LEVEL", None)
        return ResolvedConfig(
            tool_id=profile.tool_id,
            profile_id=profile.id,
            base_url=profile.base_url,
            model=effective_model,
            effort=effective_effort,
            config_dir=str(self._paths.claude_dir),
            env=env,
            warnings=warnings,
        )

    def build_environment(
        self,
        profile: Profile,
        base: Mapping[str, str] | None = None,
        *,
        model: str | None = None,
        effort: EffortLevel | None = None,
    ) -> dict[str, str]:
        resolved = self.resolve(profile, model=model, effort=effort)
        environment = clean_inherited_environment(base if base is not None else os.environ)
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
