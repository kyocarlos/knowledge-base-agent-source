"""Accounts, sessions, one-time codes and audit of the independent identity service (its own database only)."""
from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
import time
import uuid
from contextlib import contextmanager
from typing import Iterator

from .passwords import DUMMY_HASH, hash_password, password_problem, temporary_password, verify_password

CATEGORIES = ("CsitStaff", "RdApplicant")
DATA_ACCESS_LEVELS = ("ReadOnly", "Editor")
KM_ROLES = ("User", "Admin")
PROFILE_FIELDS = ("employee_no", "display_name", "department", "team", "position", "email", "extension", "category", "data_access_level")

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS identity_accounts (
        subject TEXT PRIMARY KEY, account TEXT NOT NULL UNIQUE, employee_no TEXT NOT NULL UNIQUE,
        display_name TEXT NOT NULL, department TEXT NOT NULL, team TEXT NOT NULL, position TEXT NOT NULL,
        email TEXT NOT NULL, extension TEXT NOT NULL, category TEXT NOT NULL, data_access_level TEXT NOT NULL,
        is_admin INTEGER NOT NULL, status TEXT NOT NULL, password_hash TEXT NOT NULL,
        must_change_password INTEGER NOT NULL, temporary_expires_at BIGINT,
        km_status TEXT NOT NULL, km_role TEXT, security_version BIGINT NOT NULL, km_authorization_version BIGINT NOT NULL,
        created_by TEXT, created_at BIGINT NOT NULL, updated_at BIGINT NOT NULL,
        CHECK (status IN ('Active','Disabled')), CHECK (km_status IN ('NotConfigured','Active','Disabled')))""",
    """CREATE TABLE IF NOT EXISTS identity_sessions (
        session_hash TEXT PRIMARY KEY, subject TEXT NOT NULL, security_version BIGINT NOT NULL,
        created_at BIGINT NOT NULL, expires_at BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS identity_codes (
        code_hash TEXT PRIMARY KEY, subject TEXT NOT NULL, session_hash TEXT NOT NULL, client_id TEXT NOT NULL,
        redirect_uri TEXT NOT NULL, nonce TEXT NOT NULL, challenge TEXT NOT NULL, expires_at BIGINT NOT NULL, used_at BIGINT)""",
    """CREATE TABLE IF NOT EXISTS identity_failures (
        attempt_id TEXT PRIMARY KEY, account_hash TEXT NOT NULL, occurred_at BIGINT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS identity_failures_account ON identity_failures (account_hash, occurred_at)",
    """CREATE TABLE IF NOT EXISTS identity_audit (
        event_id TEXT PRIMARY KEY, occurred_at BIGINT NOT NULL, actor TEXT, target TEXT,
        event_type TEXT NOT NULL, detail_json TEXT NOT NULL)""",
)


class IdentityError(RuntimeError):
    """A refusal whose text may be shown to the person."""


class LockedOut(IdentityError):
    pass


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def now() -> int:
    return int(time.time())


class IdentityStore:
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.is_postgres = database_url.startswith(("postgresql://", "postgres://"))
        if not self.is_postgres and not database_url.startswith("sqlite:///"):
            raise RuntimeError("KM_IDENTITY_DB_URL must be a postgresql:// or sqlite:/// URL")
        with self._connection() as db:
            if self.is_postgres:  # two workers may start at once
                db.execute("SELECT pg_advisory_xact_lock(76210421)")
            for statement in SCHEMA:
                db.execute(statement)

    @contextmanager
    def _connection(self) -> Iterator[object]:
        if self.is_postgres:
            import psycopg
            from psycopg.rows import dict_row
            with psycopg.connect(self.database_url, row_factory=dict_row, client_encoding="utf8") as connection:
                yield connection
            return
        connection = sqlite3.connect(self.database_url.removeprefix("sqlite:///"), timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def _run(self, db, statement: str, values: tuple = ()):
        return db.execute(statement.replace("?", "%s") if self.is_postgres else statement, values)

    def _audit(self, db, event: str, actor: str | None, target: str | None, **detail) -> None:
        self._run(db, "INSERT INTO identity_audit VALUES (?,?,?,?,?,?)",
                  (str(uuid.uuid4()), now(), actor, target, event, json.dumps(detail, sort_keys=True, ensure_ascii=False)))

    # ----- accounts -----
    def _account(self, db, column: str, value: str, lock: bool = False) -> dict | None:
        assert column in {"subject", "account"}
        suffix = " FOR UPDATE" if lock and self.is_postgres else ""
        row = self._run(db, f"SELECT * FROM identity_accounts WHERE {column} = ?{suffix}", (value,)).fetchone()
        return dict(row) if row else None

    def get(self, subject: str) -> dict | None:
        with self._connection() as db:
            return self._account(db, "subject", subject)

    def list_accounts(self) -> list[dict]:
        with self._connection() as db:
            return [dict(r) for r in self._run(db, "SELECT * FROM identity_accounts ORDER BY account").fetchall()]

    def _require_admin(self, db, actor: str) -> None:
        row = self._account(db, "subject", actor)
        if not row or row["status"] != "Active" or not row["is_admin"] or row["must_change_password"]:
            raise IdentityError("需要帳號管理者權限。")

    def _insert(self, db, actor: str | None, account: str, profile: dict, is_admin: bool, ttl: int) -> tuple[str, str]:
        password, subject, at = temporary_password(), str(uuid.uuid4()), now()
        try:
            self._run(db, "INSERT INTO identity_accounts (subject, account, employee_no, display_name, department, team, position, email, extension,"
                      " category, data_access_level, is_admin, status, password_hash, must_change_password, temporary_expires_at, km_status, km_role,"
                      " security_version, km_authorization_version, created_by, created_at, updated_at)"
                      " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,'Active',?,1,?,'NotConfigured',NULL,1,1,?,?,?)",
                      (subject, account, *(profile[f] for f in PROFILE_FIELDS), int(is_admin), hash_password(password), at + ttl, actor, at, at))
        except Exception as exc:
            if isinstance(exc, sqlite3.IntegrityError) or getattr(exc, "sqlstate", "") == "23505":
                raise IdentityError("帳號或工號已存在。") from None
            raise
        self._audit(db, "account_created", actor, subject, is_admin=is_admin, category=profile["category"])
        return subject, password

    def bootstrap_admin(self, account: str, profile: dict, ttl: int) -> tuple[str, str]:
        """Create the first administrator; refused as soon as any administrator exists."""
        with self._connection() as db:
            if self.is_postgres:
                db.execute("SELECT pg_advisory_xact_lock(76210422)")
            if self._run(db, "SELECT subject FROM identity_accounts WHERE is_admin = 1 LIMIT 1").fetchone():
                raise IdentityError("已有帳號管理者，不能再次初始化。")
            subject, password = self._insert(db, None, account, profile, True, ttl)
            self._run(db, "UPDATE identity_accounts SET km_status='Active', km_role='Admin' WHERE subject=?", (subject,))
            return subject, password

    def create(self, actor: str, account: str, profile: dict, is_admin: bool, ttl: int) -> tuple[str, str]:
        with self._connection() as db:
            self._require_admin(db, actor)
            return self._insert(db, actor, account, profile, is_admin, ttl)

    def _other(self, db, actor: str, subject: str) -> dict:
        self._require_admin(db, actor)
        if actor == subject:
            raise IdentityError("不能變更自己的帳號，請由另一位管理者操作。")
        row = self._account(db, "subject", subject, lock=True)
        if not row:
            raise IdentityError("找不到此帳號。")
        return row

    def update(self, actor: str, subject: str, profile: dict, is_admin: bool) -> None:
        with self._connection() as db:
            before = self._other(db, actor, subject)
            changed = [f for f in PROFILE_FIELDS if before[f] != profile[f]]
            if bool(before["is_admin"]) != is_admin:
                changed.append("is_admin")
            if not changed:
                return
            # What a session was granted on must match again; a corrected phone extension must not sign anyone out.
            bump = int(bool({"department", "category", "data_access_level", "is_admin"} & set(changed)))
            try:
                self._run(db, f"UPDATE identity_accounts SET {', '.join(f + '=?' for f in PROFILE_FIELDS)}, is_admin=?,"
                          " security_version=security_version+?, updated_at=? WHERE subject=?",
                          (*(profile[f] for f in PROFILE_FIELDS), int(is_admin), bump, now(), subject))
            except Exception as exc:
                if isinstance(exc, sqlite3.IntegrityError) or getattr(exc, "sqlstate", "") == "23505":
                    raise IdentityError("工號已被其他帳號使用。") from None
                raise
            self._audit(db, "account_updated", actor, subject, fields=changed)

    def set_status(self, actor: str, subject: str, active: bool) -> None:
        with self._connection() as db:
            self._other(db, actor, subject)
            self._run(db, "UPDATE identity_accounts SET status=?, security_version=security_version+1, updated_at=? WHERE subject=?",
                      ("Active" if active else "Disabled", now(), subject))
            self._run(db, "DELETE FROM identity_sessions WHERE subject=?", (subject,))
            self._audit(db, "account_enabled" if active else "account_disabled", actor, subject)

    def set_km_access(self, actor: str, subject: str, role: str | None) -> None:
        if role is not None and role not in KM_ROLES:
            raise IdentityError("KM 角色不正確。")
        with self._connection() as db:
            self._other(db, actor, subject)
            self._run(db, "UPDATE identity_accounts SET km_status=?, km_role=?, km_authorization_version=km_authorization_version+1, updated_at=? WHERE subject=?",
                      ("Active" if role else "Disabled", role, now(), subject))
            self._audit(db, "km_access_changed", actor, subject, role=role)

    def reissue_password(self, actor: str, subject: str, ttl: int) -> tuple[str, str]:
        password = temporary_password()
        with self._connection() as db:
            row = self._other(db, actor, subject)
            self._run(db, "UPDATE identity_accounts SET password_hash=?, must_change_password=1, temporary_expires_at=?,"
                      " security_version=security_version+1, updated_at=? WHERE subject=?", (hash_password(password), now() + ttl, now(), subject))
            self._run(db, "DELETE FROM identity_sessions WHERE subject=?", (subject,))
            self._run(db, "DELETE FROM identity_failures WHERE account_hash=?", (digest(row["account"]),))
            self._audit(db, "temporary_password_issued", actor, subject)
        return row["account"], password

    # ----- sign-in -----
    def authenticate(self, account: str, password: str, max_failures: int, lockout: int) -> dict:
        account = account.strip().lower()
        key, at = digest(account), now()
        with self._connection() as db:
            if self.is_postgres:  # parallel guesses for one account are counted one after another
                self._run(db, "SELECT pg_advisory_xact_lock(hashtext(?))", (key,))
            else:
                db.execute("BEGIN IMMEDIATE")
            failures = self._run(db, "SELECT COUNT(*) AS n FROM identity_failures WHERE account_hash=? AND occurred_at>?", (key, at - lockout)).fetchone()["n"]
            row = self._account(db, "account", account)
            locked = failures >= max_failures
            valid = verify_password(password, row["password_hash"] if row else DUMMY_HASH) and bool(row) and not locked
            expired = bool(valid and row["must_change_password"] and int(row["temporary_expires_at"] or 0) <= at)
            accepted = valid and row["status"] == "Active" and not expired
            if accepted:
                self._run(db, "DELETE FROM identity_failures WHERE account_hash=?", (key,))
            elif not locked and not valid:
                self._run(db, "INSERT INTO identity_failures VALUES (?,?,?)", (str(uuid.uuid4()), key, at))
            self._run(db, "DELETE FROM identity_failures WHERE occurred_at<=?", (at - lockout,))
            reason = "" if accepted else "locked" if locked else "expired" if expired else "refused"
            self._audit(db, "login_succeeded" if accepted else "login_failed", None, row["subject"] if row else None, reason=reason)
        if accepted:
            return row
        if locked:
            raise LockedOut("嘗試次數過多，請稍後再試。")
        if expired:
            raise IdentityError("臨時密碼已過期，請聯絡帳號管理者重新核發。")
        raise IdentityError("帳號或密碼不正確，或帳號已停用。")

    def open_session(self, subject: str, ttl: int) -> str:
        token = secrets.token_urlsafe(32)
        with self._connection() as db:
            row = self._account(db, "subject", subject)
            self._run(db, "DELETE FROM identity_sessions WHERE expires_at<=?", (now(),))
            self._run(db, "INSERT INTO identity_sessions VALUES (?,?,?,?,?)", (digest(token), subject, row["security_version"], now(), now() + ttl))
        return token

    def session_account(self, token: str) -> dict | None:
        """The account behind a session, or None once it expired or the account changed."""
        if not token:
            return None
        with self._connection() as db:
            session = self._run(db, "SELECT * FROM identity_sessions WHERE session_hash=? AND expires_at>?", (digest(token), now())).fetchone()
            row = self._account(db, "subject", session["subject"]) if session else None
        if not row or row["status"] != "Active" or row["security_version"] != session["security_version"]:
            return None
        return row

    def close_session(self, token: str) -> None:
        with self._connection() as db:
            row = self._run(db, "SELECT subject FROM identity_sessions WHERE session_hash=?", (digest(token),)).fetchone()
            if row:
                self._run(db, "DELETE FROM identity_sessions WHERE session_hash=?", (digest(token),))
                self._audit(db, "logout", row["subject"], row["subject"])

    def change_password(self, subject: str, current: str, new: str) -> None:
        with self._connection() as db:
            row = self._account(db, "subject", subject, lock=True)
            if not row or not verify_password(current, row["password_hash"]):
                raise IdentityError("目前的密碼不正確。")
            problem = password_problem(new, row["account"])
            if problem:
                raise IdentityError(problem)
            if verify_password(new, row["password_hash"]):
                raise IdentityError("新密碼不可與目前的密碼相同。")
            self._run(db, "UPDATE identity_accounts SET password_hash=?, must_change_password=0, temporary_expires_at=NULL,"
                      " security_version=security_version+1, updated_at=? WHERE subject=?", (hash_password(new), now(), subject))
            self._run(db, "DELETE FROM identity_sessions WHERE subject=?", (subject,))
            self._audit(db, "password_changed", subject, subject)

    # ----- authorization codes -----
    def issue_code(self, subject: str, session: str, client_id: str, redirect_uri: str, nonce: str, challenge: str) -> str:
        code = secrets.token_urlsafe(32)
        with self._connection() as db:
            self._run(db, "DELETE FROM identity_codes WHERE expires_at<=?", (now() - 3600,))
            self._run(db, "INSERT INTO identity_codes VALUES (?,?,?,?,?,?,?,?,NULL)",
                      (digest(code), subject, digest(session), client_id, redirect_uri, nonce, challenge, now() + 60))
        return code

    def consume_code(self, code: str) -> dict | None:
        """Single use, 60 seconds, and only while the session that asked for it is still open."""
        with self._connection() as db:
            used = self._run(db, "UPDATE identity_codes SET used_at=? WHERE code_hash=? AND used_at IS NULL AND expires_at>?", (now(), digest(code), now()))
            if used.rowcount != 1:
                return None
            row = dict(self._run(db, "SELECT * FROM identity_codes WHERE code_hash=?", (digest(code),)).fetchone())
            session = self._run(db, "SELECT security_version FROM identity_sessions WHERE session_hash=? AND expires_at>?", (row["session_hash"], now())).fetchone()
            account = self._account(db, "subject", row["subject"])
            if not session or not account or session["security_version"] != account["security_version"]:
                return None
            return {**row, "account": account}
