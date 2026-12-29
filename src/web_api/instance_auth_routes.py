"""Data-plane session callback and fail-closed Control DB grant guard."""

from __future__ import annotations

import os
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import HTTPConnection

from .. import independent_identity
from ..instance_isolation import configured_instance_id
from ..km_control import ControlAuthenticationError, ControlAuthorizationError, ControlError, ControlRegistry, issue_entry_session, verify_entry_session

SESSION_COOKIE = "km_entry_session"
DEFAULT_RETURN_PATH = "/chat-v2.html"
ALLOWED_RETURN_PATHS = frozenset({
    "/",
    "/upload",
    "/admin",
    "/admin/chunks",
    "/admin/report-reviews",
    "/skills",
    "/chat-v2.html",
    "/hub/",
    "/hub/islands.html",
    "/wifi8/",  # WiFi workspace; its in-page route (#/ai) is restored by the page itself
})
# Only health and the one-time entry callback are public.  Nginx serves the
# login page; every data-bearing HTTP route is authenticated here as well.
PUBLIC_PATHS = frozenset({"/health", "/api/auth/callback", "/api/auth/login-url"})
router = APIRouter(prefix="/api/auth", tags=["KM data-plane authorization"])


def safe_return_path(value: str | None) -> str:
    """Return only a same-origin, known KM frontend path after login."""
    if not value:
        return DEFAULT_RETURN_PATH
    parsed = urlsplit(value)
    if parsed.scheme or parsed.netloc or parsed.query or parsed.fragment or parsed.path not in ALLOWED_RETURN_PATHS:
        return DEFAULT_RETURN_PATH
    return parsed.path


def _instance_id() -> str:
    value = configured_instance_id()
    if not value:
        raise HTTPException(status_code=503, detail="KM instance isolation is not configured")
    return value


def _identity(request: Request) -> dict:
    identity = getattr(request.state, "km_identity", None)
    if not identity:
        raise HTTPException(status_code=401, detail="KM login required")
    return identity


def _verified_claims(connection: HTTPConnection, instance_id: str) -> dict:
    claims = verify_entry_session(connection.cookies.get(SESSION_COOKIE, ""), instance_id)
    profile = ControlRegistry.from_environment().validate_entry_claims(claims["sub"], instance_id, claims["role"], claims["epoch"])
    return {**claims, "profile": profile} if profile else claims


class InstanceAuthMiddleware(BaseHTTPMiddleware):
    async def __call__(self, scope, receive, send):
        # BaseHTTPMiddleware lets WebSockets through unchecked; with the independent login they need the same session.
        if scope["type"] == "websocket" and independent_identity.enabled():
            try:
                scope.setdefault("state", {})["km_identity"] = await run_in_threadpool(_verified_claims, HTTPConnection(scope), configured_instance_id() or "")
            except (ControlError, ControlAuthenticationError, ControlAuthorizationError, independent_identity.IdentityUnavailable):
                await send({"type": "websocket.close", "code": 4401})
                return
        await super().__call__(scope, receive, send)

    async def dispatch(self, request: Request, call_next):
        instance_id = configured_instance_id()
        if not instance_id:
            return await call_next(request)
        path = request.url.path
        if path in PUBLIC_PATHS:
            return await call_next(request)
        try:
            request.state.km_identity = await run_in_threadpool(_verified_claims, request, instance_id)
        except (ControlError, ControlAuthenticationError, ControlAuthorizationError, independent_identity.IdentityUnavailable):
            return Response(status_code=401, content='{"detail":"KM instance authorization required"}', media_type="application/json")
        return await call_next(request)


@router.get("/login-url")
async def login_url():
    origin = os.getenv("KM_CONTROL_PUBLIC_ORIGIN", "").rstrip("/")
    if not origin.startswith("https://") and not independent_identity.enabled():
        raise HTTPException(status_code=503, detail="KM Control origin is not configured")
    return {"login_url": origin + ("/login.html" if independent_identity.enabled() else "/control-login.html")}


@router.get("/callback")
async def callback(code: str, return_to: str | None = None):
    instance_id = _instance_id()
    try:
        user, role = ControlRegistry.from_environment().consume_login_code(code, instance_id)
        response = RedirectResponse(url=safe_return_path(return_to), status_code=303)
        # Every request is confirmed with the identity service, so the independent login does not need the short 15-minute session.
        seconds = 8 * 60 * 60 if independent_identity.enabled() else 15 * 60
        response.set_cookie(SESSION_COOKIE, issue_entry_session(user.user_id, instance_id, role, user.session_epoch, seconds), httponly=True, secure=True, samesite="strict", max_age=seconds, path="/")
        return response
    except (ControlError, ControlAuthenticationError, ControlAuthorizationError):
        raise HTTPException(status_code=401, detail="invalid or expired KM entry code")


@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie(SESSION_COOKIE, path="/")
    return {"status": "logged_out"}


@router.get("/me")
async def me(request: Request):
    identity = _identity(request)
    result = {"user_id": identity["sub"], "instance_id": identity["instance_id"], "role": identity["role"]}
    if identity.get("profile"):
        result["profile"] = {key: identity["profile"].get(key) for key in ("account", "name", "department", "category")}
    return result


def install_independent_login(app) -> bool:
    """Require the independent login on this app. Returns False, and changes nothing, unless KM_IDENTITY_MODE=independent."""
    if not independent_identity.enabled():
        return False
    if not configured_instance_id():
        raise RuntimeError("the independent login needs KM_INSTANCE_ID")
    app.add_middleware(InstanceAuthMiddleware)
    app.include_router(router)
    return True
