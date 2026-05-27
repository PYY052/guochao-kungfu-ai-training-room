from datetime import datetime, timezone
from uuid import uuid4


def create_session(exercise_id: str = "baduanjin", mode: str = "solo") -> dict:
    session_id = str(uuid4())
    return {
        "id": session_id,
        "mode": "duel" if mode == "duel" else "solo",
        "exerciseId": exercise_id or "baduanjin",
        "startedAt": datetime.now(timezone.utc),
        "frameIndex": 0,
        "players": {
            "1P": {"combo": 0, "comboMax": 0, "scoreTotal": 0, "frames": 0, "perfectCount": 0},
            "2P": {"combo": 0, "comboMax": 0, "scoreTotal": 0, "frames": 0, "perfectCount": 0},
        },
    }
