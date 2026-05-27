import base64
from dataclasses import dataclass
from typing import Any, Optional


LANDMARK_MAP = {
    "head": "NOSE",
    "leftShoulder": "LEFT_SHOULDER",
    "rightShoulder": "RIGHT_SHOULDER",
    "leftElbow": "LEFT_ELBOW",
    "rightElbow": "RIGHT_ELBOW",
    "leftWrist": "LEFT_WRIST",
    "rightWrist": "RIGHT_WRIST",
    "leftKnee": "LEFT_KNEE",
    "rightKnee": "RIGHT_KNEE",
    "leftAnkle": "LEFT_ANKLE",
    "rightAnkle": "RIGHT_ANKLE",
}


@dataclass
class PoseMetrics:
    single_leg_hold: float
    sway_frequency: float
    center_shift: float
    left_force: float
    right_force: float
    left_squat_depth: float
    right_squat_depth: float


class PoseEstimator:
    def __init__(self) -> None:
        import cv2
        import mediapipe as mp
        import numpy as np

        self.cv2 = cv2
        self.np = np
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            smooth_landmarks=True,
            enable_segmentation=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )

    def decode_base64_image(self, frame_base64: str) -> Any:
        if "," in frame_base64:
            frame_base64 = frame_base64.split(",", 1)[1]
        image_bytes = base64.b64decode(frame_base64)
        buffer = self.np.frombuffer(image_bytes, dtype=self.np.uint8)
        image = self.cv2.imdecode(buffer, self.cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("无法解析图像帧，请传入 base64 编码的 jpg/png")
        return image

    def analyze_base64_frame(self, frame_base64: str, mirror: bool = True) -> dict:
        image = self.decode_base64_image(frame_base64)
        return self.analyze_image(image, mirror=mirror)

    def analyze_image(self, image: Any, mirror: bool = True) -> dict:
        if mirror:
            image = self.cv2.flip(image, 1)

        rgb = self.cv2.cvtColor(image, self.cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        result = self.pose.process(rgb)

        if not result.pose_landmarks:
            return {"pose": None, "landmarks": [], "metrics": None, "detected": False}

        landmarks = result.pose_landmarks.landmark
        pose = self._to_frontend_pose(landmarks)
        metrics = self._extract_metrics(pose)

        return {
            "pose": pose,
            "landmarks": [
                {
                    "index": index,
                    "x": round(point.x, 5),
                    "y": round(point.y, 5),
                    "z": round(point.z, 5),
                    "visibility": round(point.visibility, 5),
                }
                for index, point in enumerate(landmarks)
            ],
            "metrics": metrics.__dict__,
            "detected": True,
        }

    def _to_frontend_pose(self, landmarks) -> dict:
        pose = {}
        pose_landmark = self.mp_pose.PoseLandmark

        for frontend_name, mediapipe_name in LANDMARK_MAP.items():
            landmark = landmarks[getattr(pose_landmark, mediapipe_name).value]
            pose[frontend_name] = {
                "x": float(self.np.clip(landmark.x, 0.0, 1.0)),
                "y": float(self.np.clip(landmark.y, 0.0, 1.0)),
                "visibility": float(landmark.visibility),
            }

        left_shoulder = pose["leftShoulder"]
        right_shoulder = pose["rightShoulder"]
        left_hip = landmarks[pose_landmark.LEFT_HIP.value]
        right_hip = landmarks[pose_landmark.RIGHT_HIP.value]

        pose["neck"] = midpoint(left_shoulder, right_shoulder)
        pose["hip"] = {
            "x": float(self.np.clip((left_hip.x + right_hip.x) / 2, 0.0, 1.0)),
            "y": float(self.np.clip((left_hip.y + right_hip.y) / 2, 0.0, 1.0)),
            "visibility": float((left_hip.visibility + right_hip.visibility) / 2),
        }
        return pose

    def _extract_metrics(self, pose: dict) -> PoseMetrics:
        hip = pose["hip"]
        left_ankle = pose["leftAnkle"]
        right_ankle = pose["rightAnkle"]
        left_knee = pose["leftKnee"]
        right_knee = pose["rightKnee"]
        left_shoulder = pose["leftShoulder"]
        right_shoulder = pose["rightShoulder"]

        stance_width = abs(left_ankle["x"] - right_ankle["x"])
        center_shift = abs(hip["x"] - 0.5)
        left_leg = abs(left_knee["y"] - left_ankle["y"])
        right_leg = abs(right_knee["y"] - right_ankle["y"])
        shoulder_tilt = abs(left_shoulder["y"] - right_shoulder["y"])

        return PoseMetrics(
            single_leg_hold=round(max(0.0, 20.0 - stance_width * 25.0), 2),
            sway_frequency=round(center_shift * 6.0 + shoulder_tilt * 4.0, 2),
            center_shift=round(center_shift, 3),
            left_force=round(float(self.np.clip(1.0 - abs(hip["x"] - left_ankle["x"]), 0.0, 1.0)), 3),
            right_force=round(float(self.np.clip(1.0 - abs(hip["x"] - right_ankle["x"]), 0.0, 1.0)), 3),
            left_squat_depth=round(float(self.np.clip(1.0 - left_leg, 0.0, 1.0)), 3),
            right_squat_depth=round(float(self.np.clip(1.0 - right_leg, 0.0, 1.0)), 3),
        )


def midpoint(a: dict, b: dict) -> dict:
    return {
        "x": float(max(0.0, min(1.0, (a["x"] + b["x"]) / 2))),
        "y": float(max(0.0, min(1.0, (a["y"] + b["y"]) / 2))),
        "visibility": float((a.get("visibility", 1.0) + b.get("visibility", 1.0)) / 2),
    }


_ESTIMATOR: Optional[PoseEstimator] = None


def get_pose_estimator() -> PoseEstimator:
    global _ESTIMATOR
    if _ESTIMATOR is None:
        _ESTIMATOR = PoseEstimator()
    return _ESTIMATOR
