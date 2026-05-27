from backend.services.data_store import read_json, write_json

USERS_FILE = "users.json"
SESSIONS_FILE = "user_sessions.json"


def list_users() -> list[dict]:
    return read_json(USERS_FILE, [])


def save_users(users: list[dict]) -> None:
    write_json(USERS_FILE, users)


def find_user_by_username(username: str) -> dict | None:
    normalized = username.strip().lower()
    return next((user for user in list_users() if user.get("username", "").lower() == normalized), None)


def find_user_by_id(user_id: str) -> dict | None:
    return next((user for user in list_users() if user.get("id") == user_id), None)


def add_user(user: dict) -> dict:
    users = list_users()
    users.append(user)
    save_users(users)
    return user


def list_sessions() -> list[dict]:
    return read_json(SESSIONS_FILE, [])


def save_sessions(sessions: list[dict]) -> None:
    write_json(SESSIONS_FILE, sessions)


def add_session(session: dict) -> dict:
    sessions = [item for item in list_sessions() if item.get("userId") != session.get("userId")]
    sessions.append(session)
    save_sessions(sessions)
    return session


def find_session_by_token(token: str) -> dict | None:
    return next((session for session in list_sessions() if session.get("token") == token), None)
