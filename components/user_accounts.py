"""Persistent CRISP user accounts, password hashing, and browser sessions."""

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

import streamlit as st

from config import BASE_DIR


DATABASE_PATH = os.path.join(BASE_DIR, "crisp_users.sqlite3")
SESSION_COOKIE = "crisp_session"
SESSION_DAYS = 14
PASSWORD_N = 1 << 14
PASSWORD_R = 8
PASSWORD_P = 1


def _connect():
    connection = sqlite3.connect(DATABASE_PATH, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 15000")
    return connection


@contextmanager
def _db():
    connection = _connect()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _now():
    return datetime.now(timezone.utc)


def _hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=PASSWORD_N, r=PASSWORD_R, p=PASSWORD_P, dklen=32
    )
    return f"scrypt${PASSWORD_N}${PASSWORD_R}${PASSWORD_P}${salt.hex()}${digest.hex()}"


def _verify_password(password, stored_hash):
    try:
        algorithm, n_value, r_value, p_value, salt_hex, expected_hex = stored_hash.split("$", 5)
        if algorithm != "scrypt":
            return False
        actual = hashlib.scrypt(
            password.encode("utf-8"), salt=bytes.fromhex(salt_hex),
            n=int(n_value), r=int(r_value), p=int(p_value), dklen=len(bytes.fromhex(expected_hex)),
        )
        return hmac.compare_digest(actual, bytes.fromhex(expected_hex))
    except (ValueError, TypeError, MemoryError):
        return False


def _legacy_credentials():
    try:
        auth = st.secrets["auth"]
        username, password = str(auth["username"]).strip(), str(auth["password"])
        return (username, password) if username and password else None
    except Exception:
        return None


def _configured_reviewer_accounts():
    """Read additional reviewer logins from the private Streamlit secrets store."""
    try:
        configured = st.secrets["reviewer_accounts"]
    except Exception:
        return []
    if not hasattr(configured, "items"):
        return []

    accounts = []
    for username, password in configured.items():
        username = str(username).strip()
        password = str(password)
        if re.fullmatch(r"[A-Za-z0-9_.-]{3,40}", username) and password:
            accounts.append((username, password))
    return accounts


def initialize_accounts():
    with _db() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                password_hash TEXT NOT NULL,
                institution TEXT NOT NULL,
                designation TEXT NOT NULL,
                access_role TEXT NOT NULL DEFAULT 'user' CHECK(access_role IN ('admin','user')),
                is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0,1)),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS auth_sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                revoked_at TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_sessions_user ON auth_sessions(user_id);
        """)

        # Migrate the existing secrets-based account once. INSERT OR IGNORE
        # preserves any previously migrated password/profile and reserves the
        # old username before self-registration can claim it.
        legacy = _legacy_credentials()
        if legacy:
            username, password = legacy
            current_time = _now().isoformat()
            email = f"legacy-{hashlib.sha256(username.casefold().encode()).hexdigest()[:12]}@legacy.invalid"
            db.execute(
                """INSERT OR IGNORE INTO users
                   (full_name,email,username,password_hash,institution,designation,access_role,is_active,created_at,updated_at)
                   VALUES(?,?,?,?,?,'Legacy administrator','admin',1,?,?)""",
                (username, email, username, _hash_password(password), "CSIR-NEERI", current_time, current_time),
            )

        # Provision additional reviewer logins configured in Streamlit Secrets.
        # Passwords are immediately scrypt-hashed and never stored in source code.
        current_time = _now().isoformat()
        for username, password in _configured_reviewer_accounts():
            normalized_username = username.casefold()
            email = f"{normalized_username}@reviewer.invalid"
            role = "admin" if normalized_username == "admin" else "user"
            db.execute(
                """INSERT OR IGNORE INTO users
                   (full_name,email,username,password_hash,institution,designation,access_role,is_active,created_at,updated_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (
                    username,
                    email,
                    username,
                    _hash_password(password),
                    "CRISP Reviewer",
                    "Administrator" if role == "admin" else "Reviewer",
                    role,
                    1,
                    current_time,
                    current_time,
                ),
            )


def register_user(full_name, email, username, password, confirm_password, institution, designation, terms_accepted):
    fields = {
        "Full name": full_name,
        "Institutional email": email,
        "Username": username,
        "Password": password,
        "Confirm password": confirm_password,
        "Institution / Organisation": institution,
        "Designation / Role": designation,
    }
    missing = [label for label, value in fields.items() if not str(value or "").strip()]
    if missing:
        return False, "Please complete all required fields: " + ", ".join(missing) + "."
    full_name, email, username = full_name.strip(), email.strip().casefold(), username.strip()
    institution, designation = institution.strip(), designation.strip()
    if len(full_name) > 120 or len(institution) > 160 or len(designation) > 120:
        return False, "Please keep names, institution, and designation within the allowed length."
    if any(ord(char) < 32 for char in full_name + email + username + institution + designation):
        return False, "Please remove control characters from the form fields."
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,40}", username):
        return False, "Username must be 3–40 characters using letters, numbers, dots, underscores, or hyphens."
    if len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        return False, "Enter a valid institutional email address."
    if password != confirm_password:
        return False, "Password and confirmation do not match."
    if len(password) < 10 or not re.search(r"[A-Z]", password) or not re.search(r"[a-z]", password) or not re.search(r"\d", password):
        return False, "Use at least 10 characters, including uppercase and lowercase letters and a number."
    if not terms_accepted:
        return False, "Please agree to the terms and conditions to create an account."

    current_time = _now().isoformat()
    try:
        with _db() as db:
            db.execute(
                """INSERT INTO users
                   (full_name,email,username,password_hash,institution,designation,access_role,is_active,created_at,updated_at)
                   VALUES(?,?,?,?,?,?,'user',1,?,?)""",
                (full_name, email, username, _hash_password(password), institution, designation, current_time, current_time),
            )
    except sqlite3.IntegrityError:
        with _db() as db:
            duplicate_username = db.execute("SELECT 1 FROM users WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
        if duplicate_username:
            return False, "That username is already registered. Choose another username."
        return False, "That email address is already registered."
    return True, "Your account was created. Sign in with your new username and password."


def authenticate(username, password):
    username = str(username or "").strip()
    if not username or not password:
        return None
    with _db() as db:
        row = db.execute("SELECT * FROM users WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
    if not row or not row["is_active"] or not _verify_password(password, row["password_hash"]):
        return None
    # Upgrade work factors in the future without changing the user's password.
    if row["password_hash"].startswith("scrypt$") and row["password_hash"].split("$")[1] != str(PASSWORD_N):
        with _db() as db:
            db.execute("UPDATE users SET password_hash=?,updated_at=? WHERE id=?", (_hash_password(password), _now().isoformat(), row["id"]))
    return public_user(row)


def public_user(row):
    return {key: row[key] for key in ("id", "full_name", "email", "username", "institution", "designation", "access_role", "is_active", "created_at")}


def create_session(user_id):
    token = secrets.token_urlsafe(36)
    now = _now()
    with _db() as db:
        db.execute("DELETE FROM auth_sessions WHERE expires_at < ? OR revoked_at IS NOT NULL", (now.isoformat(),))
        db.execute(
            "INSERT INTO auth_sessions(token_hash,user_id,created_at,expires_at) VALUES(?,?,?,?)",
            (hashlib.sha256(token.encode()).hexdigest(), user_id, now.isoformat(), (now + timedelta(days=SESSION_DAYS)).isoformat()),
        )
    return token


def restore_session():
    try:
        token = st.context.cookies.get(SESSION_COOKIE)
    except (AttributeError, RuntimeError):
        token = None
    if not token:
        return None
    return session_user(token)


def session_user(token):
    if not token:
        return None
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    with _db() as db:
        row = db.execute(
            """SELECT users.* FROM auth_sessions JOIN users ON users.id=auth_sessions.user_id
               WHERE auth_sessions.token_hash=? AND auth_sessions.revoked_at IS NULL
                 AND auth_sessions.expires_at>? AND users.is_active=1""",
            (token_hash, _now().isoformat()),
        ).fetchone()
    return public_user(row) if row else None


def set_session_cookie(token):
    cookie_name = json.dumps(SESSION_COOKIE)
    cookie_value = json.dumps(token)
    st.components.v1.html(f"""
    <script>
    (() => {{
      const secure = window.location.protocol === "https:" ? "; Secure" : "";
      document.cookie = {cookie_name} + "=" + {cookie_value} + "; Max-Age={SESSION_DAYS * 86400}; Path=/; SameSite=Lax" + secure;
    }})();
    </script>
    """, height=0, scrolling=False)


def revoke_session(token):
    if token:
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        with _db() as db:
            db.execute("UPDATE auth_sessions SET revoked_at=? WHERE token_hash=?", (_now().isoformat(), token_hash))
    cookie_name = json.dumps(SESSION_COOKIE)
    st.components.v1.html(f"""<script>
    (() => {{
      const secure = window.location.protocol === "https:" ? "; Secure" : "";
      document.cookie = {cookie_name} + "=; Max-Age=0; Path=/; SameSite=Lax" + secure;
    }})();
    </script>""", height=0, scrolling=False)


def profile_update(user_id, full_name, email, institution, designation):
    full_name, email, institution, designation = [str(value or "").strip() for value in (full_name, email, institution, designation)]
    email = email.casefold()
    if not all((full_name, email, institution, designation)):
        return False, "All profile fields are required."
    if len(full_name) > 120 or len(institution) > 160 or len(designation) > 120 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        return False, "Please check the email address and field lengths."
    try:
        with _db() as db:
            db.execute("UPDATE users SET full_name=?,email=?,institution=?,designation=?,updated_at=? WHERE id=?", (full_name, email, institution, designation, _now().isoformat(), user_id))
    except sqlite3.IntegrityError:
        return False, "That email address is already registered."
    return True, "Profile updated."


def change_password(user_id, current_password, new_password, confirm_password):
    if not current_password or not new_password or not confirm_password:
        return False, "Complete all password fields."
    if new_password != confirm_password:
        return False, "New password and confirmation do not match."
    if len(new_password) < 10 or not re.search(r"[A-Z]", new_password) or not re.search(r"[a-z]", new_password) or not re.search(r"\d", new_password):
        return False, "Use at least 10 characters, including uppercase and lowercase letters and a number."
    with _db() as db:
        user = db.execute("SELECT password_hash FROM users WHERE id=? AND is_active=1", (user_id,)).fetchone()
        if not user or not _verify_password(current_password, user["password_hash"]):
            return False, "Current password is incorrect."
        db.execute("UPDATE users SET password_hash=?,updated_at=? WHERE id=?", (_hash_password(new_password), _now().isoformat(), user_id))
        db.execute("UPDATE auth_sessions SET revoked_at=? WHERE user_id=? AND revoked_at IS NULL", (_now().isoformat(), user_id))
    return True, "Password updated. Sign in again with the new password."


def list_users():
    with _db() as db:
        rows = db.execute("SELECT id,full_name,email,username,institution,designation,access_role,is_active,created_at FROM users ORDER BY created_at").fetchall()
    return [dict(row) for row in rows]


def update_user_access(actor_id, target_id, access_role, is_active):
    if access_role not in {"admin", "user"}:
        return False, "Invalid access role."
    if actor_id == target_id and (access_role != "admin" or not is_active):
        return False, "You cannot remove your own administrator access or deactivate your own account."
    with _db() as db:
        target = db.execute("SELECT access_role,is_active FROM users WHERE id=?", (target_id,)).fetchone()
        if not target:
            return False, "Account not found."
        if target["access_role"] == "admin" and target["is_active"] and (access_role != "admin" or not is_active):
            remaining = db.execute("SELECT COUNT(*) FROM users WHERE access_role='admin' AND is_active=1 AND id<>?", (target_id,)).fetchone()[0]
            if remaining == 0:
                return False, "At least one active administrator must remain."
        db.execute("UPDATE users SET access_role=?,is_active=?,updated_at=? WHERE id=?", (access_role, int(is_active), _now().isoformat(), target_id))
        if not is_active:
            db.execute("UPDATE auth_sessions SET revoked_at=? WHERE user_id=? AND revoked_at IS NULL", (_now().isoformat(), target_id))
    return True, "Account permissions updated."


def get_current_cookie_token():
    try:
        return st.context.cookies.get(SESSION_COOKIE)
    except (AttributeError, RuntimeError):
        return None
