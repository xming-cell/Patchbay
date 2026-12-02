"""Secret storage that never lands in config.json.

Windows uses the Credential Manager (target patchbay:profile:<id>); other
platforms keep a 0600 JSON file under the app data root so the app is still
usable during development on Linux/macOS.
"""

from __future__ import annotations

import ctypes
import json
import sys
from pathlib import Path
from typing import Final, Protocol, cast

from app.core.errors import AppError
from app.core.paths import AppPaths, write_text_atomic
from app.repositories.config_store import exclusive_lock

SECRET_TARGET_PREFIX: Final = "patchbay:profile:"
SECRET_STORE_ERROR = "secret_store_error"
SECRET_STORE_CORRUPT = "secret_store_corrupt"

DWORD = ctypes.c_uint32
LPWSTR = ctypes.c_wchar_p
LPVOID = ctypes.c_void_p
BOOL = ctypes.c_int32
ERROR_NOT_FOUND = 1168
CRED_TYPE_GENERIC = 1
CRED_PERSIST_LOCAL_MACHINE = 2


def secret_target(profile_id: str) -> str:
    return f"{SECRET_TARGET_PREFIX}{profile_id}"


class SecretStore(Protocol):
    def get(self, profile_id: str) -> str | None: ...

    def set(self, profile_id: str, secret: str) -> None: ...

    def delete(self, profile_id: str) -> None: ...


class FileSecretStore:
    """Development fallback: one 0600 JSON document under the data root."""

    def __init__(self, paths: AppPaths) -> None:
        self._paths = paths

    @property
    def path(self) -> Path:
        return self._paths.secrets_dir / "secrets.json"

    def _read(self) -> dict[str, str]:
        path = self.path
        if not path.exists():
            return {}
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError as error:
            raise AppError(
                SECRET_STORE_ERROR, f"无法读取凭据文件 {path}: {error}", status_code=500
            ) from error
        if not raw.strip():
            return {}
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as error:
            raise AppError(
                SECRET_STORE_CORRUPT, f"凭据文件损坏: {path}", status_code=500
            ) from error
        if not isinstance(payload, dict):
            raise AppError(SECRET_STORE_CORRUPT, f"凭据文件结构不正确: {path}", status_code=500)
        result: dict[str, str] = {}
        for key, value in payload.items():
            if not isinstance(key, str) or not isinstance(value, str):
                raise AppError(SECRET_STORE_CORRUPT, f"凭据文件结构不正确: {path}", status_code=500)
            result[key] = value
        return result

    def _write(self, payload: dict[str, str]) -> None:
        self._paths.ensure()
        try:
            write_text_atomic(self.path, json.dumps(payload, indent=2) + "\n", mode=0o600)
        except OSError as error:
            raise AppError(
                SECRET_STORE_ERROR, f"无法写入凭据文件 {self.path}: {error}", status_code=500
            ) from error

    def get(self, profile_id: str) -> str | None:
        return self._read().get(profile_id)

    def set(self, profile_id: str, secret: str) -> None:
        with exclusive_lock(self.path.with_name(self.path.name + ".lock")):
            payload = self._read()
            payload[profile_id] = secret
            self._write(payload)

    def delete(self, profile_id: str) -> None:
        with exclusive_lock(self.path.with_name(self.path.name + ".lock")):
            payload = self._read()
            if profile_id in payload:
                del payload[profile_id]
                self._write(payload)


class _FileTime(ctypes.Structure):
    _fields_ = [("dwLowDateTime", DWORD), ("dwHighDateTime", DWORD)]


class _CredentialAttribute(ctypes.Structure):
    _fields_ = [("Keyword", LPWSTR), ("Flags", DWORD), ("ValueSize", DWORD), ("Value", LPVOID)]


class _Credential(ctypes.Structure):
    _fields_ = [
        ("Flags", DWORD),
        ("Type", DWORD),
        ("TargetName", LPWSTR),
        ("Comment", LPWSTR),
        ("LastWritten", _FileTime),
        ("CredentialBlobSize", DWORD),
        ("CredentialBlob", LPVOID),
        ("Persist", DWORD),
        ("AttributeCount", DWORD),
        ("Attributes", ctypes.POINTER(_CredentialAttribute)),
        ("TargetAlias", LPWSTR),
        ("UserName", LPWSTR),
    ]


def _advapi32() -> ctypes.CDLL:
    windll = ctypes.__dict__["WinDLL"]
    return cast(ctypes.CDLL, windll("advapi32", use_last_error=True))


class WindowsCredentialStore:
    """Store secrets as generic credentials in the Windows Credential Manager."""

    _dll: ctypes.CDLL

    def __init__(self) -> None:
        if sys.platform != "win32":
            raise RuntimeError("WindowsCredentialStore 只能在 Windows 上使用")
        self._dll = _advapi32()
        self._dll.CredReadW.argtypes = [
            LPWSTR,
            DWORD,
            DWORD,
            ctypes.POINTER(ctypes.POINTER(_Credential)),
        ]
        self._dll.CredReadW.restype = BOOL
        self._dll.CredWriteW.argtypes = [ctypes.POINTER(_Credential), DWORD]
        self._dll.CredWriteW.restype = BOOL
        self._dll.CredDeleteW.argtypes = [LPWSTR, DWORD, DWORD]
        self._dll.CredDeleteW.restype = BOOL
        self._dll.CredFree.argtypes = [LPVOID]
        self._dll.CredFree.restype = None

    def _last_error(self) -> int:
        return int(ctypes.__dict__["get_last_error"]())

    def get(self, profile_id: str) -> str | None:
        pointer = ctypes.POINTER(_Credential)()
        target = ctypes.c_wchar_p(secret_target(profile_id))
        ok = self._dll.CredReadW(target, CRED_TYPE_GENERIC, 0, ctypes.byref(pointer))
        if not ok:
            error = self._last_error()
            if error == ERROR_NOT_FOUND:
                return None
            raise AppError(
                SECRET_STORE_ERROR, f"读取凭据失败 (profile {profile_id})", status_code=500
            )
        try:
            credential = pointer.contents
            blob = ctypes.string_at(credential.CredentialBlob, credential.CredentialBlobSize)
            return blob.decode("utf-8", errors="replace")
        finally:
            self._dll.CredFree(pointer)

    def set(self, profile_id: str, secret: str) -> None:
        target = ctypes.c_wchar_p(secret_target(profile_id))
        blob = secret.encode("utf-8")
        buffer = ctypes.create_string_buffer(blob, len(blob))
        credential = _Credential()
        credential.Type = CRED_TYPE_GENERIC
        credential.TargetName = target
        credential.CredentialBlobSize = len(blob)
        credential.CredentialBlob = ctypes.cast(buffer, LPVOID)
        credential.Persist = CRED_PERSIST_LOCAL_MACHINE
        credential.UserName = "patchbay"
        ok = self._dll.CredWriteW(ctypes.byref(credential), 0)
        if not ok:
            raise AppError(
                SECRET_STORE_ERROR, f"保存凭据失败 (profile {profile_id})", status_code=500
            )

    def delete(self, profile_id: str) -> None:
        target = ctypes.c_wchar_p(secret_target(profile_id))
        ok = self._dll.CredDeleteW(target, CRED_TYPE_GENERIC, 0)
        if not ok:
            error = self._last_error()
            if error != ERROR_NOT_FOUND:
                raise AppError(
                    SECRET_STORE_ERROR, f"删除凭据失败 (profile {profile_id})", status_code=500
                )


def create_secret_store(paths: AppPaths) -> SecretStore:
    if sys.platform == "win32":
        return WindowsCredentialStore()
    return FileSecretStore(paths)
