"""Deployment settings; every missing or unsafe value stops the service."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


class IdentityConfigError(RuntimeError):
    pass


def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise IdentityConfigError(f"missing {name}")
    return value


def _secret(name: str) -> str:
    """Read NAME_FILE (preferred) or NAME."""
    path = os.getenv(name + "_FILE", "").strip()
    try:
        value = Path(path).read_text(encoding="utf-8").strip() if path else _required(name)
    except OSError as exc:
        raise IdentityConfigError(f"{name}_FILE is unavailable") from exc
    if len(value) < 32:
        raise IdentityConfigError(f"{name} must contain at least 32 characters")
    return value


def _number(name: str, default: int, low: int, high: int) -> int:
    try:
        value = int(os.getenv(name) or default)
    except ValueError as exc:
        raise IdentityConfigError(f"{name} must be a number") from exc
    if not low <= value <= high:
        raise IdentityConfigError(f"{name} must be between {low} and {high}")
    return value


def require_safe_url(name: str, value: str) -> str:
    """https anywhere; plain http only on this computer."""
    parts = urlsplit(value)
    if not parts.hostname or parts.username or parts.fragment or not (
        parts.scheme == "https" or (parts.scheme == "http" and parts.hostname in LOOPBACK_HOSTS)
    ):
        raise IdentityConfigError(f"{name} must be https (http is allowed on localhost only)")
    return value


@dataclass(frozen=True)
class Client:
    client_id: str
    secret: str
    redirect_uris: tuple[str, ...]
    post_logout_redirect_uris: tuple[str, ...]


@dataclass(frozen=True)
class IdentitySettings:
    issuer: str
    database_url: str
    signing_key_file: str
    session_key: str
    client: Client
    display_name: str
    departments: tuple[str, ...]
    email_domain: str
    session_seconds: int
    temporary_password_seconds: int
    max_failures: int
    lockout_seconds: int

    @classmethod
    def from_environment(cls) -> "IdentitySettings":
        issuer = require_safe_url("KM_IDENTITY_ISSUER", _required("KM_IDENTITY_ISSUER")).rstrip("/")
        redirects = tuple(require_safe_url("KM_IDENTITY_CLIENT_REDIRECT_URIS", v) for v in _required("KM_IDENTITY_CLIENT_REDIRECT_URIS").split())
        logouts = tuple(require_safe_url("KM_IDENTITY_CLIENT_POST_LOGOUT_URIS", v) for v in os.getenv("KM_IDENTITY_CLIENT_POST_LOGOUT_URIS", "").split())
        try:
            departments = json.loads(_required("KM_IDENTITY_DEPARTMENTS_JSON"))
        except json.JSONDecodeError as exc:
            raise IdentityConfigError("KM_IDENTITY_DEPARTMENTS_JSON must be a JSON list") from exc
        if not isinstance(departments, list) or not departments or any(not isinstance(d, str) or not d.strip() for d in departments):
            raise IdentityConfigError("KM_IDENTITY_DEPARTMENTS_JSON must be a non-empty list of names")
        return cls(
            issuer=issuer,
            database_url=_required("KM_IDENTITY_DB_URL"),
            signing_key_file=_required("KM_IDENTITY_SIGNING_KEY_FILE"),
            session_key=_secret("KM_IDENTITY_SESSION_KEY"),
            client=Client(_required("KM_IDENTITY_CLIENT_ID"), _secret("KM_IDENTITY_CLIENT_SECRET"), redirects, logouts),
            display_name=os.getenv("KM_IDENTITY_DISPLAY_NAME", "").strip() or "知識群島",
            departments=tuple(d.strip() for d in departments),
            email_domain=os.getenv("KM_IDENTITY_EMAIL_DOMAIN", "").strip().lower().lstrip("@"),
            session_seconds=_number("KM_IDENTITY_SESSION_SECONDS", 8 * 3600, 300, 24 * 3600),
            temporary_password_seconds=_number("KM_IDENTITY_TEMP_PASSWORD_SECONDS", 24 * 3600, 300, 7 * 24 * 3600),
            max_failures=_number("KM_IDENTITY_MAX_FAILURES", 5, 3, 50),
            lockout_seconds=_number("KM_IDENTITY_LOCKOUT_SECONDS", 15 * 60, 1, 24 * 3600),
        )

    @property
    def secure_cookies(self) -> bool:
        return self.issuer.startswith("https://")
