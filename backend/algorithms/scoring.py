import math
from typing import Dict, Iterable, Optional

JOINTS = [
    "head",
    "neck",
    "leftShoulder",
    "rightShoulder",
    "leftElbow",
    "rightElbow",
    "leftWrist",
    "rightWrist",
    "hip",
    "leftKnee",
    "rightKnee",
    "leftAnkle",
    "rightAnkle",
]


def clamp(value: float, min_value: float, max_value: float) -> float:
    return max(min_value, min(max_value, value))


def seeded_noise(seed: float) -> float:
    value = math.sin(seed * 999) * 10000
    return value - math.floor(value)


def build_master_pose(exercise_id: str, frame_index: int = 0) -> dict:
    phase = frame_index / 8
    lift = math.sin(phase) * 0.16
    sway = math.cos(phase * 0.7) * 0.08
    wide = 0.13 if exercise_id == "wuqinxi" else 0.07
    low = 0.08 if exercise_id == "taichi" else 0.03

    return {
        "head": {"x": 0.5 + sway * 0.15, "y": 0.12},
        "neck": {"x": 0.5, "y": 0.22},
        "leftShoulder": {"x": 0.38 - wide * 0.2, "y": 0.27},
        "rightShoulder": {"x": 0.62 + wide * 0.2, "y": 0.27},
        "leftElbow": {"x": 0.29 - wide, "y": 0.42 - lift},
        "rightElbow": {"x": 0.71 + wide, "y": 0.42 + lift * 0.25},
        "leftWrist": {"x": 0.23 - wide, "y": 0.58 - lift * 1.1},
        "rightWrist": {"x": 0.77 + wide, "y": 0.58 + lift * 0.5},
        "hip": {"x": 0.5 + sway, "y": 0.56 + low},
        "leftKnee": {"x": 0.42 - wide * 0.35, "y": 0.74 + low},
        "rightKnee": {"x": 0.58 + wide * 0.35, "y": 0.74 + low * 0.3},
        "leftAnkle": {"x": 0.39 - wide * 0.4, "y": 0.94},
        "rightAnkle": {"x": 0.61 + wide * 0.4, "y": 0.94},
    }


def simulate_user_pose(master_pose: dict, player: str, frame_index: int, quality_bias: float = 0) -> dict:
    pose = {}
    player_offset = 29 if player == "2P" else 7

    for index, joint in enumerate(JOINTS):
        source = master_pose[joint]
        noise = (seeded_noise(frame_index + index + player_offset) - 0.5) * (0.12 - quality_bias)
        vertical_noise = (seeded_noise(frame_index * 2 + index + player_offset) - 0.5) * (0.11 - quality_bias)
        pose[joint] = {
            "x": clamp(source["x"] + noise, 0.04, 0.96),
            "y": clamp(source["y"] + vertical_noise, 0.05, 0.96),
        }
    return pose


def score_pose(user_pose: dict, master_pose: dict, previous_combo: int = 0) -> dict:
    total_distance = 0.0
    errors = []

    for joint in JOINTS:
        user = user_pose.get(joint)
        master = master_pose.get(joint)
        if not user or not master:
            continue
        distance = math.hypot(user["x"] - master["x"], user["y"] - master["y"])
        total_distance += distance
        if distance > 0.105:
            errors.append(
                {
                    "joint": joint,
                    "severity": int(clamp(round(distance * 100), 1, 20)),
                    "tip": build_tip(joint, user, master),
                }
            )

    avg_distance = total_distance / len(JOINTS)
    score = round(clamp(100 - avg_distance * 360, 35, 100))
    grade = "Perfect" if score >= 92 else "Great" if score >= 78 else "Good" if score >= 62 else "Keep"
    combo = previous_combo + 1 if grade == "Perfect" else 0

    return {
        "score": score,
        "grade": grade,
        "combo": combo,
        "comboBurst": combo > 0 and combo % 3 == 0,
        "errors": errors[:3],
    }


def build_tip(joint: str, user: dict, master: dict) -> str:
    direction = "再抬高" if user["y"] > master["y"] else "稍微放低"
    side = "左" if "left" in joint else "右" if "right" in joint else ""
    names = {
        "Elbow": "肘",
        "Wrist": "腕",
        "Knee": "膝",
        "Ankle": "踝",
        "Shoulder": "肩",
    }
    for key, label in names.items():
        if key in joint:
            return f"{side}{label}{direction}"
    if joint == "hip":
        return "重心向左收回" if user["x"] > master["x"] else "重心向右打开"
    return "身体轴线保持稳定"


def score_frame(
    exercise_id: str,
    frame_index: int = 0,
    mode: str = "solo",
    players: Optional[dict] = None,
) -> dict:
    players = players or {}
    master_pose = build_master_pose(exercise_id, frame_index)
    result = {"masterPose": master_pose, "players": {}}
    player_ids: Iterable[str] = ["1P", "2P"] if mode == "duel" else ["1P"]

    for player in player_ids:
        player_input = players.get(player, {})
        combo = int(player_input.get("combo", 0))
        quality_bias = 0.015 if player == "2P" else 0.025
        user_pose = player_input.get("pose") or simulate_user_pose(master_pose, player, frame_index, quality_bias)
        result["players"][player] = {
            "pose": user_pose,
            **score_pose(user_pose, master_pose, combo),
        }

    return result
