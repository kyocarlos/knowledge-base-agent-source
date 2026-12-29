"""獨立登入：登入服務本身，以及 KM 端以真實 HTTP 接上後的登入、撤權與故障行為。"""
from __future__ import annotations

import re
import socket
import threading
import time
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
import uvicorn
from fastapi import FastAPI, Request, WebSocket
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from km_identity.app import create_app
from km_identity.config import IdentityConfigError, IdentitySettings
from km_identity.store import IdentityError, IdentityStore, LockedOut

PROFILE = {"employee_no": "T001", "display_name": "測試管理者", "department": "CSIT", "team": "", "position": "工程師", "email": "admin@example.test",
           "extension": "", "category": "CsitStaff", "data_access_level": "Editor"}
PASSWORD = "test-only-Password-1"
KM = "http://localhost:3999"


@pytest.fixture
def env(monkeypatch, tmp_path):
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    issuer, secret = f"http://localhost:{port}", "s" * 40
    values = {
        "KM_IDENTITY_ISSUER": issuer, "KM_IDENTITY_DB_URL": f"sqlite:///{tmp_path / 'identity.sqlite3'}", "KM_IDENTITY_SIGNING_KEY_FILE": str(tmp_path / "signing.pem"),
        "KM_IDENTITY_SESSION_KEY": "k" * 40, "KM_IDENTITY_CLIENT_ID": "km-local", "KM_IDENTITY_CLIENT_SECRET": secret,
        "KM_IDENTITY_CLIENT_REDIRECT_URIS": KM + "/oidc/callback", "KM_IDENTITY_CLIENT_POST_LOGOUT_URIS": KM + "/oidc/logout/callback",
        "KM_IDENTITY_DEPARTMENTS_JSON": '["CSIT","RD1"]', "KM_IDENTITY_MODE": "independent", "KM_IDENTITY_INTERNAL_URL": issuer, "KM_IDENTITY_INSTANCE_IDS": "da40",
        "KM_OIDC_ENABLED": "true", "KM_OIDC_ISSUER": issuer, "KM_OIDC_AUTHORIZATION_ENDPOINT": issuer + "/connect/authorize", "KM_OIDC_TOKEN_ENDPOINT": issuer + "/connect/token",
        "KM_OIDC_JWKS_URI": issuer + "/connect/jwks", "KM_OIDC_END_SESSION_ENDPOINT": issuer + "/connect/logout", "KM_OIDC_CLIENT_ID": "km-local", "KM_OIDC_CLIENT_AUTH_METHOD": "client_secret_basic",
        "KM_OIDC_CLIENT_SECRET": secret, "KM_OIDC_REDIRECT_URI": KM + "/oidc/callback", "KM_OIDC_POST_LOGOUT_REDIRECT_URI": KM + "/oidc/logout/callback",
        "KM_OIDC_CLAIM_MAPPING_JSON": '{"account":"account","name":"name","email":"email","department":"department"}',
        "KM_CONTROL_DB_URL": f"sqlite:///{tmp_path / 'control.sqlite3'}", "KM_CONTROL_SESSION_SIGNING_KEY": "c" * 40, "KM_ENTRY_SESSION_SIGNING_KEY": "e" * 40, "KM_OIDC_BINDING_SIGNING_KEY": "b" * 40,
        "KM_ENABLED_INSTANCE_IDS": "da40", "KM_DA40_PUBLIC_ORIGIN": KM, "KM_INSTANCE_ID": "da40",
    }
    for name in ("KM_OIDC_CLIENT_SECRET_FILE", "KM_IDENTITY_CLIENT_SECRET_FILE", "KM_IDENTITY_SESSION_KEY_FILE", "KM_IDENTITY_ALLOWED_CATEGORIES", "KM_IDENTITY_EMAIL_DOMAIN"):
        monkeypatch.delenv(name, raising=False)
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    return port


@pytest.fixture
def store(env):
    return IdentityStore(IdentitySettings.from_environment().database_url)


@pytest.fixture
def people(store):
    """An administrator and a colleague who both already replaced their temporary passwords."""
    admin, first = store.bootstrap_admin("admin", PROFILE, 3600)
    store.change_password(admin, first, PASSWORD)
    user, first = store.create(admin, "colleague", {**PROFILE, "employee_no": "T002", "display_name": "測試同事"}, False, 3600)
    store.change_password(user, first, PASSWORD)
    store.set_km_access(admin, user, "User")
    return admin, user


@pytest.fixture
def server(env):
    """The identity service on a real port: KM reaches it with ordinary HTTP."""
    running = uvicorn.Server(uvicorn.Config(create_app(), host="127.0.0.1", port=env, log_level="warning"))
    thread = threading.Thread(target=running.run, daemon=True)
    thread.start()
    deadline = time.time() + 10
    while not running.started and time.time() < deadline:
        time.sleep(0.02)
    assert running.started
    yield running
    running.should_exit = True
    thread.join(10)


def token_of(html: str) -> str:
    return re.search(r'name="csrf" value="([0-9a-f]{64})"', html).group(1)


def sign_in(browser: httpx.Client, path: str, account: str, password: str = PASSWORD) -> httpx.Response:
    page = browser.get(path, follow_redirects=True)
    fields = dict(re.findall(r'type="hidden" name="(\w+)" value="([^"]*)"', page.text))
    fields["return_to"] = fields["return_to"].replace("&amp;", "&")
    return browser.post("/account/login", data={**fields, "account": account, "password": password})


def data_plane() -> FastAPI:
    from src.web_api.instance_auth_routes import install_independent_login
    app = FastAPI()

    @app.get("/api/secret")
    async def secret(request: Request):
        return {"name": request.state.km_identity["profile"]["name"]}

    @app.websocket("/ws")
    async def socket_route(websocket: WebSocket):
        await websocket.accept()
        await websocket.send_json(websocket.scope["state"]["km_identity"]["sub"])

    assert install_independent_login(app)
    return app


def km_login(env, account="colleague"):
    """Whole browser journey: KM -> identity sign-in -> KM callback -> data plane session."""
    from app.control_main import app as control
    km, data = TestClient(control, base_url=KM.replace("http", "https")), TestClient(data_plane(), base_url=KM.replace("http", "https"))
    start = km.get("/oidc/login", follow_redirects=False)
    with httpx.Client(base_url=f"http://localhost:{env}") as browser:
        answer = sign_in(browser, start.headers["location"], account)
        back = browser.get(answer.headers["location"])
    assert back.status_code == 302, back.text
    location = urlsplit(back.headers["location"])
    done = km.get(f"{location.path}?{location.query}", follow_redirects=False)
    if done.status_code != 303:
        return done, km, data
    chosen = km.post("/api/auth/select-instance?return_to=/hub/islands.html", json={"instance_id": "da40"}, headers={"origin": KM})
    assert chosen.status_code == 200, chosen.text
    entry = urlsplit(chosen.json()["redirect_url"])
    entered = data.get(f"{entry.path}?{entry.query}", follow_redirects=False)
    assert entered.headers["location"] == "/hub/islands.html"
    return done, km, data


# ----- identity service -----
def test_first_sign_in_must_replace_the_temporary_password(env, store):
    subject, temporary = store.bootstrap_admin("admin", PROFILE, 3600)
    with TestClient(create_app(), base_url=f"http://localhost:{env}", follow_redirects=False) as browser:
        assert sign_in(browser, "/account/login", "admin", temporary).headers["location"].startswith("/account/password")
        assert browser.get("/admin/accounts").status_code == 401          # nothing else works before that
        page = browser.get("/account/password").text
        form = {"csrf": token_of(page), "return_to": "", "current": temporary, "new": PASSWORD, "again": PASSWORD}
        assert browser.post("/account/password", data={**form, "new": "short", "again": "short"}).status_code == 400
        assert browser.post("/account/password", data=form).status_code == 303
        assert browser.get("/admin/accounts").status_code == 200
    with pytest.raises(IdentityError):
        store.authenticate("admin", temporary, 5, 60)
    with pytest.raises(IdentityError):
        store.bootstrap_admin("second", {**PROFILE, "employee_no": "T9"}, 3600)


def test_expired_temporary_password_is_refused(store):
    _, temporary = store.bootstrap_admin("admin", PROFILE, -1)
    with pytest.raises(IdentityError, match="過期"):
        store.authenticate("admin", temporary, 5, 60)


def test_repeated_failures_lock_the_account_and_unknown_accounts_look_the_same(store, people):
    for account in ("colleague", "nobody"):
        messages = set()
        for _ in range(5):
            with pytest.raises(IdentityError) as refused:
                store.authenticate(account, "wrong", 5, 60)
            messages.add(str(refused.value))
        assert messages == {"帳號或密碼不正確，或帳號已停用。"}
        with pytest.raises(LockedOut):
            store.authenticate(account, PASSWORD, 5, 60)


def test_admin_pages_create_open_and_disable_an_account(env, store, people):
    with TestClient(create_app(), base_url=f"http://localhost:{env}", follow_redirects=False) as browser:
        sign_in(browser, "/account/login", "admin")
        token = token_of(browser.get("/admin/accounts").text)
        form = {**PROFILE, "account": "new.person", "employee_no": "T003", "display_name": "<b>新同事</b>", "csrf": token}
        assert browser.post("/admin/accounts", data={**form, "csrf": "0" * 64}).status_code == 403
        assert browser.post("/admin/accounts", data={**form, "department": "不存在"}).status_code == 400
        created = browser.post("/admin/accounts", data=form)
        password = re.search(r'class="secret">([^<]+)<', created.text).group(1)
        assert store.authenticate("new.person", password, 5, 60)["km_status"] == "NotConfigured"
        listing = browser.get("/admin/accounts").text
        assert "&lt;b&gt;新同事" in listing and "<b>新同事" not in listing
        assert password not in listing
        subject = next(r["subject"] for r in store.list_accounts() if r["account"] == "new.person")
        assert browser.post(f"/admin/accounts/{subject}/km-access", data={"csrf": token, "role": "User"}).status_code == 303
        assert browser.post(f"/admin/accounts/{subject}/status", data={"csrf": token, "active": "0"}).status_code == 303
        with pytest.raises(IdentityError):
            store.authenticate("new.person", password, 5, 60)
        assert browser.post(f"/admin/accounts/{people[0]}/status", data={"csrf": token, "active": "0"}).status_code == 400  # not oneself


def test_ordinary_account_cannot_manage_accounts(env, store, people):
    with TestClient(create_app(), base_url=f"http://localhost:{env}", follow_redirects=False) as browser:
        page = sign_in(browser, "/account/login", "colleague")
        assert page.status_code == 303 and browser.get("/admin/accounts").status_code == 403
    with pytest.raises(IdentityError):
        store.set_km_access(people[1], people[0], None)


def test_authorize_and_token_reject_misuse(env, store, people):
    good = {"client_id": "km-local", "redirect_uri": KM + "/oidc/callback", "response_type": "code", "scope": "openid", "state": "s", "nonce": "n",
            "code_challenge": "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM", "code_challenge_method": "S256"}
    verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
    auth = ("km-local", "s" * 40)
    with TestClient(create_app(), base_url=f"http://localhost:{env}", follow_redirects=False) as browser:
        assert browser.get("/connect/authorize", params={**good, "redirect_uri": "https://evil.example/cb"}).status_code == 400
        assert browser.get("/connect/authorize", params={**good, "code_challenge_method": "plain"}).status_code == 400
        sign_in(browser, "/account/login?return_to=https://evil.example/", "colleague")

        def code():
            return parse_qs(urlsplit(browser.get("/connect/authorize", params=good).headers["location"]).query)["code"][0]

        def redeem(value, credentials=auth, **changes):
            return browser.post("/connect/token", auth=credentials, data={"grant_type": "authorization_code", "code": value, "redirect_uri": KM + "/oidc/callback", "code_verifier": verifier, **changes})

        assert redeem(code(), ("km-local", "wrong")).status_code == 401
        assert redeem(code(), code_verifier="x" * 43).status_code == 400
        value = code()
        assert redeem(value).status_code == 200 and redeem(value).status_code == 400   # single use
        assert browser.get(f"/internal/km/access-status/{people[1]}").status_code == 401
        value = code()
        store.set_status(people[0], people[1], False)
        assert redeem(value).status_code == 400


def test_login_never_redirects_to_another_site(env, people):
    with TestClient(create_app(), base_url=f"http://localhost:{env}", follow_redirects=False) as browser:
        for target in ("https://evil.example/", "//evil.example/", "/\\evil.example", "/admin/accounts/../../x"):
            browser.cookies.clear()
            page = browser.get("/account/login", params={"return_to": target}).text
            answer = browser.post("/account/login", data={"csrf": token_of(page), "return_to": target, "account": "colleague", "password": PASSWORD})
            assert answer.headers["location"] == "/"


def test_plain_http_is_for_this_computer_only(env, monkeypatch):
    monkeypatch.setenv("KM_IDENTITY_ISSUER", "http://identity.example.test")
    with pytest.raises(IdentityConfigError):
        IdentitySettings.from_environment()


# ----- KM connected to the service -----
def test_colleague_signs_in_to_km_and_is_known_by_name(env, server, people):
    done, km, data = km_login(env)
    assert done.headers["location"] == "/login.html"
    assert data.get("/api/secret").json() == {"name": "測試同事"}
    assert data.get("/api/auth/me").json()["profile"] == {"account": "colleague", "name": "測試同事", "department": "CSIT", "category": "CsitStaff"}
    assert km.get("/api/auth/me").json()["is_admin"] is False
    with data.websocket_connect("/ws", headers={"cookie": f"km_entry_session={data.cookies['km_entry_session']}"}) as ws:
        assert ws.receive_json() == data.get("/api/auth/me").json()["user_id"]


def test_requests_without_a_session_are_refused(env, server):
    data = TestClient(data_plane(), base_url="https://localhost:3999")
    assert data.get("/api/secret").status_code == 401
    with pytest.raises(WebSocketDisconnect):
        with data.websocket_connect("/ws"):
            pass


@pytest.mark.parametrize("change", ["disable", "revoke", "role", "department", "password"])
def test_a_central_change_ends_open_km_sessions_at_once(env, server, store, people, change):
    admin, user = people
    _, km, data = km_login(env)
    assert data.get("/api/secret").status_code == 200
    {"disable": lambda: store.set_status(admin, user, False), "revoke": lambda: store.set_km_access(admin, user, None), "role": lambda: store.set_km_access(admin, user, "Admin"),
     "department": lambda: store.update(admin, user, {**PROFILE, "employee_no": "T002", "department": "RD1"}, False),
     "password": lambda: store.reissue_password(admin, user, 3600)}[change]()
    assert data.get("/api/secret").status_code == 401
    assert km.get("/api/auth/me").status_code == 401


def test_signing_in_again_does_not_revive_an_old_session(env, server, store, people):
    _, _, old = km_login(env)
    store.set_km_access(people[0], people[1], "Admin")
    _, km, new = km_login(env)
    assert new.get("/api/auth/me").json()["role"] == "admin" and km.get("/api/auth/me").json()["is_admin"] is True
    assert old.get("/api/secret").status_code == 401


def test_km_refuses_when_the_identity_service_is_down(env, server, people, monkeypatch):
    _, km, data = km_login(env)
    monkeypatch.setenv("KM_IDENTITY_INTERNAL_URL", "http://127.0.0.1:9")
    assert data.get("/api/secret").status_code == 401 and km.get("/api/auth/me").status_code == 401


def test_other_departments_are_refused_until_the_deployment_allows_them(env, server, store, people, monkeypatch):
    store.update(people[0], people[1], {**PROFILE, "employee_no": "T002", "department": "RD1", "category": "RdApplicant"}, False)
    assert km_login(env)[0].status_code == 401
    monkeypatch.setenv("KM_IDENTITY_ALLOWED_CATEGORIES", "CsitStaff,RdApplicant")
    assert km_login(env)[2].get("/api/secret").status_code == 200


def test_local_passwords_and_bindings_are_retired_only_in_this_mode(env, monkeypatch):
    from app.control_main import app as control
    from src.km_control import ControlRegistry
    ControlRegistry.from_environment().bootstrap_admin("old-admin", PASSWORD)
    km, credentials = TestClient(control, base_url="https://localhost:3999"), {"username": "old-admin", "password": PASSWORD}
    assert km.post("/api/auth/login", json=credentials).status_code == 410
    assert km.post("/api/auth/register", json=credentials).status_code == 410
    monkeypatch.setenv("KM_IDENTITY_MODE", "off")
    assert km.post("/api/auth/login", json=credentials).status_code == 200
    monkeypatch.setenv("KM_IDENTITY_MODE", "independent")
    assert km.get("/api/auth/me").status_code == 401                     # an old local session is not enough


def test_the_login_is_off_unless_it_is_switched_on(env, monkeypatch):
    from src.web_api.instance_auth_routes import install_independent_login
    monkeypatch.delenv("KM_IDENTITY_MODE")
    app = FastAPI()
    assert install_independent_login(app) is False and not app.user_middleware


def test_older_oidc_shell_stays_off_in_independent_mode(monkeypatch):
    from app.core.config import OIDCSettings as ShellOIDCSettings

    monkeypatch.setenv("KM_OIDC_ENABLED", "true")
    monkeypatch.setenv("KM_OIDC_ISSUER", "http://localhost:4680")
    monkeypatch.delenv("KM_IDENTITY_MODE", raising=False)
    with pytest.raises(ValueError, match="HTTPS"):
        ShellOIDCSettings.from_env()
    monkeypatch.setenv("KM_IDENTITY_MODE", "independent")
    assert ShellOIDCSettings.from_env().enabled is False
