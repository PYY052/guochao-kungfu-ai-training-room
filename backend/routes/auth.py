from fastapi import APIRouter, Depends

from backend.models import LoginRequest, RegisterRequest
from backend.services.auth_service import get_current_user, login_user, public_user, register_user

router = APIRouter()


@router.post("/register")
def register(payload: RegisterRequest) -> dict:
    return register_user(payload.username, payload.password, payload.elderName, payload.phone)


@router.post("/login")
def login(payload: LoginRequest) -> dict:
    return login_user(payload.username, payload.password)


@router.get("/me")
def me(user: dict = Depends(get_current_user)) -> dict:
    return {"user": public_user(user)}
