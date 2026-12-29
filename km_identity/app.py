"""OpenID Connect (Authorization Code + PKCE S256) sign-in service with its own accounts."""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re
import secrets
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from . import pages
from .config import IdentityConfigError, IdentitySettings
from .store import CATEGORIES, DATA_ACCESS_LEVELS, PROFILE_FIELDS, IdentityError, IdentityStore, now

SESSION_COOKIE = "km_identity_session"
CSRF_COOKIE = "km_identity_csrf"
MAX_FORM_BYTES = 32 * 1024
ACCOUNT_PATTERN = re.compile(r"[a-z0-9][a-z0-9._-]{1,99}")
EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
ADMIN_PATH = re.compile(r"/admin/accounts(/[0-9a-f-]{36})?")


class SigningKey:
    """RS256 key kept in a private file; created on first start."""

    def __init__(self, path: str):
        file = Path(path)
        if not file.exists():
            pem = rsa.generate_private_key(public_exponent=65537, key_size=2048).private_bytes(
                serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
            handle, temporary = tempfile.mkstemp(dir=file.parent)  # mode 0600
            with os.fdopen(handle, "wb") as stream:
                stream.write(pem)
            try:
                os.link(temporary, file)  # never replaces a key another worker has just created
            except FileExistsError:
                pass
            finally:
                os.unlink(temporary)
        if os.name == "posix" and file.stat().st_mode & 0o077:
            raise IdentityConfigError("KM_IDENTITY_SIGNING_KEY_FILE must not be readable by others (chmod 600)")
        self.private = serialization.load_pem_private_key(file.read_bytes(), password=None)
        public = jwt.algorithms.RSAAlgorithm.to_jwk(self.private.public_key(), as_dict=True)
        thumbprint = hashlib.sha256(f'{{"e":"{public["e"]}","kty":"RSA","n":"{public["n"]}"}}'.encode()).digest()
        self.kid = base64.urlsafe_b64encode(thumbprint).decode().rstrip("=")
        self.jwks = {"keys": [{"kty": "RSA", "use": "sig", "alg": "RS256", "kid": self.kid, "n": public["n"], "e": public["e"]}]}


def create_app(settings: IdentitySettings | None = None) -> FastAPI:
    settings = settings or IdentitySettings.from_environment()
    store, key, name = IdentityStore(settings.database_url), SigningKey(settings.signing_key_file), settings.display_name
    app = FastAPI(title="KM Identity", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.store = store
    # The browser follows the sign-in form's redirect back to KM, so KM's origin must be an allowed form target.
    client_origins = sorted({f"{p.scheme}://{p.netloc}" for p in map(urlsplit, settings.client.redirect_uris + settings.client.post_logout_redirect_uris)})
    policy = f"default-src 'none'; style-src 'unsafe-inline'; form-action 'self' {' '.join(client_origins)}; frame-ancestors 'none'; base-uri 'none'"

    @app.middleware("http")
    async def headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.update({"Cache-Control": "no-store", "Content-Security-Policy": policy, "X-Content-Type-Options": "nosniff",
                                 "X-Frame-Options": "DENY", "Referrer-Policy": "same-origin"})
        if settings.secure_cookies:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        return response

    # ----- helpers -----
    def cookie(response, cookie_name: str, value: str, seconds: int) -> None:
        response.set_cookie(cookie_name, value, max_age=seconds, httponly=True, secure=settings.secure_cookies, samesite="lax", path="/")

    def csrf_for(nonce: str) -> str:
        return hmac.new(settings.session_key.encode(), b"csrf:" + nonce.encode(), hashlib.sha256).hexdigest()

    def page(request: Request, render, status: int = 200) -> HTMLResponse:
        """Render a page that holds a form; `render` receives the token of this browser."""
        nonce = request.cookies.get(CSRF_COOKIE) or secrets.token_urlsafe(24)
        response = HTMLResponse(render(csrf_for(nonce)), status_code=status)
        cookie(response, CSRF_COOKIE, nonce, settings.session_seconds)
        return response

    async def form(request: Request) -> dict[str, str]:
        body = b""
        async for chunk in request.stream():
            body += chunk
            if len(body) > MAX_FORM_BYTES:
                raise HTTPException(413)
        try:
            values = {k: v[-1] for k, v in parse_qs(body.decode("utf-8"), keep_blank_values=True, max_num_fields=40).items()}
        except ValueError as exc:
            raise HTTPException(400) from exc
        nonce = request.cookies.get(CSRF_COOKIE, "")
        if not nonce or not hmac.compare_digest(values.get("csrf", "").encode(), csrf_for(nonce).encode()):
            raise HTTPException(403, "表單已過期，請返回上一頁重新整理。")
        return values

    async def current(request: Request) -> dict | None:
        return await run_in_threadpool(store.session_account, request.cookies.get(SESSION_COOKIE, ""))

    def safe_return(value: str) -> str:
        parts = urlsplit(value)
        if parts.scheme or parts.netloc or "\\" in value or not (parts.path == "/connect/authorize" or ADMIN_PATH.fullmatch(parts.path)):
            return "/"
        return value

    def go(target: str) -> RedirectResponse:
        return RedirectResponse(target, status_code=303)

    def to_login(return_to: str) -> RedirectResponse:
        return go("/account/login?" + urlencode({"return_to": return_to}))

    def basic_client(request: Request) -> bool:
        scheme, _, value = request.headers.get("authorization", "").partition(" ")
        try:
            client_id, _, secret = base64.b64decode(value, validate=True).decode("utf-8").partition(":")
        except ValueError:
            return False
        same_id = hmac.compare_digest(client_id.encode(), settings.client.client_id.encode())
        return hmac.compare_digest(secret.encode(), settings.client.secret.encode()) and same_id and scheme.lower() == "basic"

    @app.exception_handler(HTTPException)
    async def failure(request: Request, exc: HTTPException):
        if request.url.path.startswith(("/connect/token", "/internal/")):
            return JSONResponse({"error": str(exc.detail)}, status_code=exc.status_code)
        return HTMLResponse(pages.notice(name, "無法完成", str(exc.detail), '<p><a href="/">返回</a></p>'), status_code=exc.status_code)

    # ----- OpenID Connect -----
    @app.get("/health")
    def health():
        store.get("health")
        return {"status": "healthy", "service": "km-identity"}

    @app.get("/.well-known/openid-configuration")
    def discovery():
        base = settings.issuer
        return {"issuer": base, "authorization_endpoint": base + "/connect/authorize", "token_endpoint": base + "/connect/token",
                "jwks_uri": base + "/connect/jwks", "end_session_endpoint": base + "/connect/logout", "response_types_supported": ["code"],
                "grant_types_supported": ["authorization_code"], "subject_types_supported": ["public"], "id_token_signing_alg_values_supported": ["RS256"],
                "token_endpoint_auth_methods_supported": ["client_secret_basic"], "code_challenge_methods_supported": ["S256"], "scopes_supported": ["openid", "profile", "email"]}

    @app.get("/connect/jwks")
    def jwks():
        return key.jwks

    @app.get("/connect/authorize")
    async def authorize(request: Request):
        query = request.query_params
        redirect_uri = query.get("redirect_uri", "")
        # Never redirect to an address that is not registered, not even with an error.
        if query.get("client_id") != settings.client.client_id or redirect_uri not in settings.client.redirect_uris:
            raise HTTPException(400, "登入要求來自未登記的系統。")
        if (query.get("response_type") != "code" or "openid" not in query.get("scope", "").split() or query.get("code_challenge_method") != "S256"
                or not re.fullmatch(r"[A-Za-z0-9_-]{43}", query.get("code_challenge", "")) or not query.get("state") or not query.get("nonce")):
            raise HTTPException(400, "登入要求不完整，請從知識群島重新登入。")
        here = "/connect/authorize?" + str(request.url.query)
        account = await current(request)
        if not account:
            return to_login(here)
        if account["must_change_password"]:
            return go("/account/password?" + urlencode({"return_to": here}))
        if account["km_status"] != "Active":
            return page(request, lambda token: pages.notice(name, "尚未開通", "你的帳號沒有知識群島的使用資格，請聯絡帳號管理者開通。",
                        f'<form method="post" action="/account/logout"><input type="hidden" name="csrf" value="{token}"><button class="plain">改用其他帳號</button></form>'), 403)
        code = await run_in_threadpool(store.issue_code, account["subject"], request.cookies[SESSION_COOKIE], settings.client.client_id,
                                       redirect_uri, query["nonce"], query["code_challenge"])
        separator = "&" if urlsplit(redirect_uri).query else "?"
        return RedirectResponse(redirect_uri + separator + urlencode({"code": code, "state": query["state"]}), status_code=302)

    @app.post("/connect/token")
    async def token(request: Request):
        if not basic_client(request):
            raise HTTPException(401, "invalid_client")
        body = await request.body()
        if len(body) > MAX_FORM_BYTES:
            raise HTTPException(413, "invalid_request")
        try:
            values = {k: v[-1] for k, v in parse_qs(body.decode("utf-8"), max_num_fields=20).items()}
        except ValueError:
            raise HTTPException(400, "invalid_request") from None
        if values.get("grant_type") != "authorization_code":
            raise HTTPException(400, "unsupported_grant_type")
        grant = await run_in_threadpool(store.consume_code, values.get("code", ""))
        challenge = base64.urlsafe_b64encode(hashlib.sha256(values.get("code_verifier", "").encode()).digest()).decode().rstrip("=")
        if (not grant or grant["redirect_uri"] != values.get("redirect_uri") or not hmac.compare_digest(challenge, grant["challenge"])
                or grant["account"]["status"] != "Active" or grant["account"]["km_status"] != "Active"):
            raise HTTPException(400, "invalid_grant")
        row, issued_at = grant["account"], now()
        claims = {"iss": settings.issuer, "aud": settings.client.client_id, "sub": row["subject"], "iat": issued_at, "exp": issued_at + 300, "nonce": grant["nonce"],
                  "account": row["account"], "name": row["display_name"], "email": row["email"], "department": row["department"], "csit_roles": [row["category"]],
                  "data_access_level": row["data_access_level"], "security_version": row["security_version"], "km_role": row["km_role"], "km_authorization_version": row["km_authorization_version"]}
        return {"id_token": jwt.encode(claims, key.private, algorithm="RS256", headers={"kid": key.kid}), "token_type": "Bearer", "expires_in": 300,
                "access_token": secrets.token_urlsafe(32)}  # required by the protocol; no endpoint accepts it

    @app.get("/connect/logout")
    async def end_session(request: Request, post_logout_redirect_uri: str = "", state: str = ""):
        target = "/account/login"
        if post_logout_redirect_uri:
            if post_logout_redirect_uri not in settings.client.post_logout_redirect_uris:
                raise HTTPException(400, "登出後的網址沒有登記。")
            target = post_logout_redirect_uri + (("&" if urlsplit(post_logout_redirect_uri).query else "?") + urlencode({"state": state}) if state else "")
        if not await current(request):
            return go(target)
        return page(request, lambda token: pages.logout(name, token, target))

    @app.get("/internal/km/access-status/{subject}")
    def access_status(subject: str, request: Request):
        """What KM asks on every request. Same fields as the reference contract, answered from this service's own accounts."""
        if not basic_client(request):
            raise HTTPException(401, "invalid_client")
        row = store.get(subject)
        if not row:
            raise HTTPException(404, "unknown_subject")
        return {"subject": row["subject"], "account": row["account"], "displayName": row["display_name"], "department": row["department"],
                "identityCategory": row["category"], "dataAccessLevel": row["data_access_level"], "kmAccessStatus": row["km_status"], "kmRole": row["km_role"],
                "isActive": row["status"] == "Active", "securityVersion": row["security_version"], "kmAuthorizationVersion": row["km_authorization_version"],
                "checkedAtUtc": datetime.now(timezone.utc).isoformat()}

    # ----- sign-in pages -----
    @app.get("/")
    async def root(request: Request):
        account = await current(request)
        if not account:
            return go("/account/login")
        if account["must_change_password"]:
            return go("/account/password")
        return page(request, lambda token: pages.home(name, token, account))

    @app.get("/account/login")
    async def login_page(request: Request, return_to: str = ""):
        target = safe_return(return_to)
        if await current(request):
            return go(target)
        return page(request, lambda token: pages.login(name, token, target))

    @app.post("/account/login")
    async def login(request: Request):
        values = await form(request)
        target = safe_return(values.get("return_to", ""))
        try:
            account = await run_in_threadpool(store.authenticate, values.get("account", ""), values.get("password", ""), settings.max_failures, settings.lockout_seconds)
        except IdentityError as exc:
            message = str(exc)
            return page(request, lambda token: pages.login(name, token, target, values.get("account", "")[:100], message), 401)
        session = await run_in_threadpool(store.open_session, account["subject"], settings.session_seconds)
        response = go("/account/password?" + urlencode({"return_to": target}) if account["must_change_password"] else target)
        cookie(response, SESSION_COOKIE, session, settings.session_seconds)
        cookie(response, CSRF_COOKIE, secrets.token_urlsafe(24), settings.session_seconds)
        return response

    @app.get("/account/password")
    async def password_page(request: Request, return_to: str = ""):
        account = await current(request)
        if not account:
            return to_login(safe_return(return_to))
        return page(request, lambda token: pages.change_password(name, token, safe_return(return_to), bool(account["must_change_password"])))

    @app.post("/account/password")
    async def password(request: Request):
        values, account = await form(request), await current(request)
        target = safe_return(values.get("return_to", ""))
        if not account:
            return to_login(target)
        try:
            if values.get("new", "") != values.get("again", ""):
                raise IdentityError("兩次輸入的新密碼不同。")
            await run_in_threadpool(store.change_password, account["subject"], values.get("current", ""), values.get("new", ""))
        except IdentityError as exc:
            message = str(exc)
            return page(request, lambda token: pages.change_password(name, token, target, bool(account["must_change_password"]), message), 400)
        response = go(target)
        cookie(response, SESSION_COOKIE, await run_in_threadpool(store.open_session, account["subject"], settings.session_seconds), settings.session_seconds)
        return response

    @app.post("/account/logout")
    async def logout(request: Request):
        values = await form(request)
        target = values.get("return_to", "")
        allowed = any(target == uri or target.startswith(uri + "?state=") for uri in settings.client.post_logout_redirect_uris)
        await run_in_threadpool(store.close_session, request.cookies.get(SESSION_COOKIE, ""))
        response = go(target if allowed else "/account/login")
        response.delete_cookie(SESSION_COOKIE, path="/")
        return response

    # ----- account administration -----
    async def admin(request: Request) -> dict:
        account = await current(request)
        if not account or account["must_change_password"]:
            raise HTTPException(401, "請先登入。")
        if not account["is_admin"]:
            raise HTTPException(403, "需要帳號管理者權限。")
        return account

    def profile(values: dict) -> dict:
        result = {f: values.get(f, "").strip() for f in PROFILE_FIELDS}
        if any(not result[f] for f in ("employee_no", "display_name", "department", "position", "email")):
            raise IdentityError("請填寫所有必填欄位。")
        if any(len(v) > 100 or any(ord(c) < 32 for c in v) for v in result.values()):
            raise IdentityError("欄位內容過長或含有不允許的字元。")
        if result["category"] not in CATEGORIES or result["data_access_level"] not in DATA_ACCESS_LEVELS:
            raise IdentityError("請選擇身分類別與資料操作權限。")
        if not EMAIL_PATTERN.fullmatch(result["email"]) or (settings.email_domain and not result["email"].lower().endswith("@" + settings.email_domain)):
            raise IdentityError(f"Email 必須使用 @{settings.email_domain} 網域。" if settings.email_domain else "Email 格式不正確。")
        return result

    def check_department(value: str, before: str = "") -> None:
        if value not in settings.departments and value != before:
            raise IdentityError("請從清單選擇部門。")

    @app.get("/admin/accounts")
    async def list_accounts(request: Request):
        if not await current(request):
            return to_login("/admin/accounts")
        await admin(request)
        rows = await run_in_threadpool(store.list_accounts)
        return page(request, lambda token: pages.accounts(name, token, rows, settings.departments))

    @app.post("/admin/accounts")
    async def create_account(request: Request):
        values, actor = await form(request), await admin(request)
        account = values.get("account", "").strip().lower()
        try:
            if not ACCOUNT_PATTERN.fullmatch(account):
                raise IdentityError("帳號只能使用英文、數字、點、底線與連字號，至少 2 個字元。")
            data = profile(values)
            check_department(data["department"])
            subject, password = await run_in_threadpool(store.create, actor["subject"], account, data, values.get("is_admin") == "1", settings.temporary_password_seconds)
        except IdentityError as exc:
            message, rows = str(exc), await run_in_threadpool(store.list_accounts)
            return page(request, lambda token: pages.accounts(name, token, rows, settings.departments, values, message), 400)
        return page(request, lambda token: pages.issued(name, token, subject, account, password, settings.temporary_password_seconds // 3600))

    async def show(request: Request, subject: str, actor: dict, error: str = "", done: str = "", values: dict | None = None):
        row = await run_in_threadpool(store.get, subject)
        if not row:
            raise HTTPException(404, "找不到此帳號。")
        return page(request, lambda token: pages.account(name, token, row, settings.departments, subject == actor["subject"], error, done, values), 400 if error else 200)

    @app.get("/admin/accounts/{subject}")
    async def account_page(subject: str, request: Request, saved: str = ""):
        if not await current(request):
            return to_login(request.url.path)
        return await show(request, subject, await admin(request), done="已儲存。" if saved else "")

    @app.post("/admin/accounts/{subject}")
    async def update_account(subject: str, request: Request):
        values, actor = await form(request), await admin(request)
        try:
            data, before = profile(values), await run_in_threadpool(store.get, subject)
            check_department(data["department"], before["department"] if before else "")
            await run_in_threadpool(store.update, actor["subject"], subject, data, values.get("is_admin") == "1")
        except IdentityError as exc:
            return await show(request, subject, actor, error=str(exc), values=values)
        return go(f"/admin/accounts/{subject}?saved=1")

    @app.post("/admin/accounts/{subject}/km-access")
    async def km_access(subject: str, request: Request):
        values, actor = await form(request), await admin(request)
        try:
            await run_in_threadpool(store.set_km_access, actor["subject"], subject, values.get("role") or None)
        except IdentityError as exc:
            return await show(request, subject, actor, error=str(exc))
        return go(f"/admin/accounts/{subject}?saved=1")

    @app.post("/admin/accounts/{subject}/status")
    async def account_status(subject: str, request: Request):
        values, actor = await form(request), await admin(request)
        if values.get("active") not in {"0", "1"}:
            raise HTTPException(400, "狀態不正確。")
        try:
            await run_in_threadpool(store.set_status, actor["subject"], subject, values["active"] == "1")
        except IdentityError as exc:
            return await show(request, subject, actor, error=str(exc))
        return go(f"/admin/accounts/{subject}?saved=1")

    @app.post("/admin/accounts/{subject}/password")
    async def reissue(subject: str, request: Request):
        await form(request)
        actor = await admin(request)
        try:
            account, password = await run_in_threadpool(store.reissue_password, actor["subject"], subject, settings.temporary_password_seconds)
        except IdentityError as exc:
            return await show(request, subject, actor, error=str(exc))
        return page(request, lambda token: pages.issued(name, token, subject, account, password, settings.temporary_password_seconds // 3600))

    return app
