"""Head-turn estimate from the 5 YuNet landmarks.

yaw_ratio = (nose offset from the midpoint between the eyes) / (distance between the eyes).
~0 when looking straight at the camera. Positive = nose moves to the image's right, i.e. the
person turned toward THEIR left (camera is not mirrored). Negative = turned toward their right.
"""
import numpy as np


def yaw_ratio(landmarks: np.ndarray) -> float:
    right_eye, left_eye, nose = landmarks[0], landmarks[1], landmarks[2]
    eye_dist = float(left_eye[0] - right_eye[0])
    if eye_dist < 8:  # degenerate / extreme profile
        return 0.0
    mid_x = (left_eye[0] + right_eye[0]) / 2.0
    return float((nose[0] - mid_x) / eye_dist)
