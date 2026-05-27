from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    username: str
    password: str
    elderName: str = ""
    phone: Optional[str] = None


class LoginRequest(BaseModel):
    username: str
    password: str


class StartSessionRequest(BaseModel):
    exerciseId: str = "baduanjin"
    mode: str = "solo"


class PlayerFrame(BaseModel):
    pose: Optional[Dict[str, Dict[str, float]]] = None
    frameBase64: Optional[str] = None
    combo: int = 0


class FrameRequest(BaseModel):
    sessionId: str
    players: Dict[str, PlayerFrame] = Field(default_factory=dict)


class FinishSessionRequest(BaseModel):
    sessionId: str
    duration: Optional[float] = None


class HighlightRequest(BaseModel):
    recordId: Optional[str] = None


class VisionFrameRequest(BaseModel):
    frameBase64: str
    mirror: bool = True


JsonDict = Dict[str, Any]
