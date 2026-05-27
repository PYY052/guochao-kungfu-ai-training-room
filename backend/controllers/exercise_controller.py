from backend.services.data_store import get_exercises


def list_exercises() -> dict:
    return {"exercises": get_exercises()}
