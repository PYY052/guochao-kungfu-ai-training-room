import hashlib
import secrets
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import Header, HTTPException

from backend.repositories.user_repository import (
    add_session,
    add_user,
    find_session_by_token,
    find_user_by_id,
    find_user_by_username,
)


def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    password_salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), password_salt.encode("utf-8"), 120000)
    return password_salt, digest.hex()


def public_user(user: dict) -> dict:
    return {
        "id": user["id"],
        "username": user["username"],
        "elderName": user.get("elderName") or user["username"],
        "phone": user.get("phone"),
        "createdAt": user.get("createdAt"),
    }


def register_user(username: str, password: str, elder_name: str = "", phone: str | None = None) -> dict:
    normalized = username.strip()
    if len(normalized) < 3:
        raise HTTPException(status_code=400, detail="用户名至少需要 3 个字符")
    if len(password) < 6:
        raise HTTPException(status_code=400, detail="密码至少需要 6 个字符")
    if find_user_by_username(normalized):
        raise HTTPException(status_code=409, detail="该用户名已注册")

    salt, password_hash = hash_password(password)
    user = add_user(
        {
            "id": str(uuid4()),
            "username": normalized,
            "elderName": elder_name.strip() or normalized,
            "phone": phone,
            "passwordSalt": salt,
            "passwordHash": password_hash,
            "createdAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "profile": {"riskPreference": "gentle", "defaultMode": "solo"},
        }
    )
    return create_login_response(user)


def login_user(username: str, password: str) -> dict:
    user = find_user_by_username(username)
    if not user:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    _, password_hash = hash_password(password, user["passwordSalt"])
    if not secrets.compare_digest(password_hash, user["passwordHash"]):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    return create_login_response(user)


def create_login_response(user: dict) -> dict:
    token = secrets.token_urlsafe(32)
    add_session(
        {
            "token": token,
            "userId": user["id"],
            "createdAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
    )
    return {"token": token, "user": public_user(user)}


def user_from_token(token: str) -> dict | None:
    session = find_session_by_token(token)
    if not session:
        return None
    return find_user_by_id(session["userId"])


def get_current_user(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="请先登录")
    user = user_from_token(authorization.removeprefix("Bearer ").strip())
    if not user:
        raise HTTPException(status_code=401, detail="登录状态已失效")
    return user
