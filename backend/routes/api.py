from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Header, HTTPException

from backend.algorithms.health_risk import build_weekly_report
from backend.algorithms.scoring import score_frame
from backend.models import (
    FinishSessionRequest,
    FrameRequest,
    HighlightRequest,
    StartSessionRequest,
    VisionFrameRequest,
)
from backend.services.auth_service import user_from_token
from backend.services.dashboard import build_dashboard
from backend.services.data_store import get_exercises, get_health, get_records, save_records
from backend.vision.pose_estimator import get_pose_estimator

router = APIRouter()
sessions: dict[str, dict] = {}


def optional_user(authorization: str | None) -> dict | None:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    return user_from_token(authorization.removeprefix("Bearer ").strip())


def records_for_user(authorization: str | None) -> list[dict]:
    user = optional_user(authorization)
    records = get_records()
    if not user:
        return records
    personal_records = [record for record in records if record.get("userId") == user["id"]]
    return personal_records or records


@router.get("/exercises")
def exercises() -> dict:
    return {"exercises": get_exercises()}


@router.get("/dashboard")
def dashboard(authorization: str | None = Header(default=None)) -> dict:
    return build_dashboard(records_for_user(authorization))


@router.get("/health/report")
def health_report(authorization: str | None = Header(default=None)) -> dict:
    return build_weekly_report(get_health(), records_for_user(authorization))


@router.post("/vision/analyze-frame")
def analyze_frame(payload: VisionFrameRequest) -> dict:
    return get_pose_estimator().analyze_base64_frame(payload.frameBase64, mirror=payload.mirror)


@router.post("/session/start")
def start_session(payload: StartSessionRequest, authorization: str | None = Header(default=None)) -> dict:
    mode = "duel" if payload.mode in {"duel", "pk"} else "solo"
    user = optional_user(authorization)
    session_id = str(uuid4())
    sessions[session_id] = {
        "id": session_id,
        "mode": mode,
        "userId": user["id"] if user else None,
        "exerciseId": payload.exerciseId or "baduanjin",
        "startedAt": datetime.now(timezone.utc),
        "frameIndex": 0,
        "players": {
            "1P": {"combo": 0, "comboMax": 0, "scoreTotal": 0, "frames": 0, "perfectCount": 0},
            "2P": {"combo": 0, "comboMax": 0, "scoreTotal": 0, "frames": 0, "perfectCount": 0},
        },
    }
    return {"sessionId": session_id, "mode": mode}


@router.post("/session/frame")
def session_frame(payload: FrameRequest) -> dict:
    session = sessions.get(payload.sessionId)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    players = {}
    for player_id, state in session["players"].items():
        request_player = payload.players.get(player_id)
        pose = request_player.pose if request_player else None

        if request_player and request_player.frameBase64:
            analysis = get_pose_estimator().analyze_base64_frame(request_player.frameBase64)
            pose = analysis["pose"] or pose

        players[player_id] = {"combo": state["combo"], "pose": pose}

    result = score_frame(
        exercise_id=session["exerciseId"],
        frame_index=session["frameIndex"],
        mode=session["mode"],
        players=players,
    )

    for player_id, frame in result["players"].items():
        state = session["players"][player_id]
        state["combo"] = frame["combo"]
        state["comboMax"] = max(state["comboMax"], frame["combo"])
        state["scoreTotal"] += frame["score"]
        state["frames"] += 1
        if frame["grade"] == "Perfect":
            state["perfectCount"] += 1

    session["frameIndex"] += 1
    return {"frameIndex": session["frameIndex"], **result}


@router.post("/session/finish")
def finish_session(payload: FinishSessionRequest) -> dict:
    session = sessions.get(payload.sessionId)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    exercises_data = get_exercises()
    records = get_records()
    record = build_record(session, payload.duration, exercises_data)
    records.append(record)
    save_records(records[-200:])
    sessions.pop(payload.sessionId, None)
    return {"record": record}


@router.post("/highlight")
def highlight(payload: HighlightRequest, authorization: str | None = Header(default=None)) -> dict:
    records = records_for_user(authorization)
    record = next((item for item in records if item.get("id") == payload.recordId), records[-1] if records else None)
    verse = "云开见月，气血长虹" if record and record.get("score", 0) >= 90 else "静水深流，日日精进"
    return {"poster": {"title": "长者气血海报", "seal": "功成一刻", "verse": verse, "record": record}}


def build_record(session: dict, duration: float | None, exercises_data: list[dict]) -> dict:
    exercise = next(
        (item for item in exercises_data if item.get("id") == session["exerciseId"]),
        exercises_data[0] if exercises_data else {},
    )
    player_scores = [
        player["scoreTotal"] / max(1, player["frames"])
        for player in session["players"].values()
        if player["frames"] > 0 or session["mode"] == "duel"
    ]
    score = round(sum(player_scores) / max(1, len(player_scores)))
    duration_value = float(duration or exercise.get("duration", 10))
    winner = None
    if session["mode"] == "duel":
        winner = "1P" if session["players"]["1P"]["scoreTotal"] >= session["players"]["2P"]["scoreTotal"] else "2P"

    record = {
        "id": f"R-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid4().hex[:4]}",
        "userId": session.get("userId"),
        "mode": session["mode"],
        "exerciseId": session["exerciseId"],
        "exerciseName": exercise.get("name", "国潮功法"),
        "score": score,
        "calories": max(12, round(duration_value * (4.2 if session["mode"] == "duel" else 3.1))),
        "duration": duration_value,
        "comboMax": max(player["comboMax"] for player in session["players"].values()),
        "perfectCount": sum(player["perfectCount"] for player in session["players"].values()),
        "createdAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }
    if winner:
        record["winner"] = winner
    return record
