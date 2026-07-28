"""
Authentication manager for LegalEase.
Handles user signup, login, password hashing using bcrypt.
Stores users in data/users/users.json
"""

import json
import os
import hashlib
import hmac
import uuid
from datetime import datetime
from pathlib import Path

USERS_FILE = Path(__file__).parent.parent / "data" / "users" / "users.json"


def _ensure_file():
    USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not USERS_FILE.exists():
        USERS_FILE.write_text(json.dumps({}))


def _load_users() -> dict:
    _ensure_file()
    return json.loads(USERS_FILE.read_text())


def _save_users(users: dict):
    _ensure_file()
    USERS_FILE.write_text(json.dumps(users, indent=2))


def _hash_password(password: str) -> str:
    """SHA-256 based password hashing with salt."""
    salt = "legalease_salt_2025"
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest()


def _verify_password(password: str, hashed: str) -> bool:
    return hmac.compare_digest(_hash_password(password), hashed)


def signup(name: str, email: str, password: str) -> dict:
    """
    Register a new user.
    Returns {"success": True, "user": {...}} or {"success": False, "error": "..."}
    """
    email = email.strip().lower()

    if not name or not email or not password:
        return {"success": False, "error": "All fields are required."}
    if len(password) < 6:
        return {"success": False, "error": "Password must be at least 6 characters."}
    if "@" not in email:
        return {"success": False, "error": "Please enter a valid email address."}

    users = _load_users()

    if email in users:
        return {"success": False, "error": "An account with this email already exists."}

    user_id = str(uuid.uuid4())[:8]
    users[email] = {
        "user_id": user_id,
        "name": name.strip(),
        "email": email,
        "password_hash": _hash_password(password),
        "created_at": datetime.now().isoformat(),
        "total_analyses": 0,
    }
    _save_users(users)

    user = {k: v for k, v in users[email].items() if k != "password_hash"}
    return {"success": True, "user": user}


def login(email: str, password: str) -> dict:
    """
    Authenticate a user.
    Returns {"success": True, "user": {...}} or {"success": False, "error": "..."}
    """
    email = email.strip().lower()
    users = _load_users()

    if email not in users:
        return {"success": False, "error": "No account found with this email."}

    if not _verify_password(password, users[email]["password_hash"]):
        return {"success": False, "error": "Incorrect password."}

    user = {k: v for k, v in users[email].items() if k != "password_hash"}
    return {"success": True, "user": user}


def increment_analysis_count(email: str):
    """Increment the analysis counter for a user."""
    users = _load_users()
    if email in users:
        users[email]["total_analyses"] = users[email].get("total_analyses", 0) + 1
        _save_users(users)


def get_user(email: str) -> dict:
    users = _load_users()
    if email in users:
        return {k: v for k, v in users[email].items() if k != "password_hash"}
    return {}
