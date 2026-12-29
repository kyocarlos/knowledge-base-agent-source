"""KM side of the independent login: accounts and KM eligibility come only from km_identity.

Off unless KM_IDENTITY_MODE=independent. Once on, local passwords and manual bindings no longer sign anyone in, and every request asks the
identity service again: a disabled account, a changed department or role, or an unreachable service refuses the request.
"""
from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass
from urllib.parse import quote

import requests

from .instance_isolation import VALID_INSTANCE_IDS
from .oidc_control import OIDCError, OIDCSettings

MODE = "independent"
CATEGORIES = frozenset({"CsitStaff", "RdApplicant"})
MARKER_PREFIX = "!km-identity-v1!"  # stored in place of a password hash; verify_password never accepts it


class IdentityUnavailable(RuntimeError):
    """The current state could not be confirmed; callers must refuse."""


def enabled() -> bool:
    value = os.getenv("KM_IDENTITY_MODE", "").strip().lower()
    if value not in {"", "off", MODE}:
        raise RuntimeError("KM_IDENTITY_MODE must be 'independent' or 'off'")
    return value == MODE


def instance_ids() -> tuple[str, ...]:
    """Data planes every eligible account may enter; a deployment setting, never a request value."""
    values = tuple(sorted({v.strip().lower() for v in os.getenv("KM_IDENTITY_INSTANCE_IDS", "").split(",") if v.strip()}))
    if not values or not set(values) <= VALID_INSTANCE_IDS:
        raise IdentityUnavailable("KM_IDENTITY_INSTANCE_IDS is not configured")
    return values


def allowed_categories() -> frozenset[str]:
    """CSIT staff only by default: this KM has no per-document permission yet, so another department would see everything."""
    values = frozenset(v.strip() for v in os.getenv("KM_IDENTITY_ALLOWED_CATEGORIES", "CsitStaff").split(",") if v.strip())
    if not values or not values <= CATEGORIES:
        raise IdentityUnavailable("KM_IDENTITY_ALLOWED_CATEGORIES is invalid")
    return values


def user_id_for(issuer: str, subject: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, json.dumps(["km-identity-v1", issuer, subject], separators=(",", ":"))))


@dataclass(frozen=True)
class Access:
    subject: str
    account: str
    name: str
    department: str
    category: str
    km_role: str
    security_version: int
    km_authorization_version: int

    @property
    def marker(self) -> str:
        return f"{MARKER_PREFIX}{self.security_version}:{self.km_authorization_version}"

    @property
    def instance_role(self) -> str:
        return self.km_role.lower()


def fetch_access(subject: str) -> Access | None:
    """Ask the identity service. None = refused; IdentityUnavailable = could not be confirmed."""
    try:
        settings = OIDCSettings.from_environment()
        base = os.getenv("KM_IDENTITY_INTERNAL_URL", "").strip().rstrip("/")
        if not base:
            raise IdentityUnavailable("KM_IDENTITY_INTERNAL_URL is not configured")
        response = requests.get(f"{base}/internal/km/access-status/{quote(subject, safe='')}", auth=(settings.client_id, settings._client_secret()),
                                timeout=5, allow_redirects=False)
        if response.status_code == 404:
            return None
        if response.status_code != 200:
            raise IdentityUnavailable("identity service refused the status request")
        value = response.json()
        if value["subject"] != subject:
            raise IdentityUnavailable("identity service answered for another account")
        if value["isActive"] is not True or value["kmAccessStatus"] != "Active" or value["kmRole"] not in {"User", "Admin"}:
            return None
        if value["identityCategory"] not in allowed_categories():
            return None
        return Access(subject, str(value["account"]), str(value["displayName"]), str(value["department"]), value["identityCategory"], value["kmRole"],
                      int(value["securityVersion"]), int(value["kmAuthorizationVersion"]))
    except (OIDCError, requests.RequestException, ValueError, KeyError, TypeError) as exc:
        raise IdentityUnavailable("identity service is unavailable") from exc
