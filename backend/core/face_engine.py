"""Face detection + recognition engine (OpenCV YuNet detector + SFace recogniser, run through ONNX).

Why these models: permissive licences (MIT / Apache-2.0), CPU-fast, no dlib/CMake build.
The class is the only place that touches the models, so another engine (e.g. InsightFace) can be
swapped in later without touching services.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass

import cv2
import numpy as np
from django.conf import settings

from core.exceptions import FaceLockError, QualityError


@dataclass
class DetectedFace:
    box: tuple[int, int, int, int]  # x, y, w, h
    score: float
    landmarks: np.ndarray  # 5x2: right eye, left eye, nose, right mouth, left mouth (image coordinates)
    row: np.ndarray  # raw 15-value row, needed by the recogniser for alignment


class FaceEngine:
    _instance: "FaceEngine | None" = None
    _lock = threading.Lock()

    def __init__(self):
        cfg = settings.FACELOCK
        det = cfg["MODELS_DIR"] / cfg["DETECTOR_MODEL"]
        rec = cfg["MODELS_DIR"] / cfg["RECOGNIZER_MODEL"]
        if not det.exists() or not rec.exists():
            raise FaceLockError(
                "Face models missing. Run: python scripts/download_models.py", "models_missing"
            )
        self._det_path, self._rec_path = str(det), str(rec)
        self._detector = cv2.FaceDetectorYN.create(self._det_path, "", (320, 320), cfg["MIN_DETECTION_SCORE"], 0.3, 5000)
        self._recognizer = cv2.FaceRecognizerSF.create(self._rec_path, "")
        self._run_lock = threading.Lock()  # OpenCV DNN objects are not thread-safe

    @classmethod
    def get(cls) -> "FaceEngine":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def detect(self, img: np.ndarray) -> list[DetectedFace]:
        h, w = img.shape[:2]
        with self._run_lock:
            self._detector.setInputSize((w, h))
            _, rows = self._detector.detect(img)
        faces = []
        for r in rows if rows is not None else []:
            x, y, fw, fh = (int(v) for v in r[:4])
            faces.append(DetectedFace((x, y, fw, fh), float(r[14]), r[4:14].reshape(5, 2).copy(), r))
        return sorted(faces, key=lambda f: -(f.box[2] * f.box[3]))

    def embed(self, img: np.ndarray, face: DetectedFace) -> np.ndarray:
        with self._run_lock:
            aligned = self._recognizer.alignCrop(img, face.row)
            feat = self._recognizer.feature(aligned)
        vec = feat.flatten().astype(np.float32)
        return vec / (np.linalg.norm(vec) + 1e-9)

    def check_quality(self, img: np.ndarray, face: DetectedFace) -> None:
        """Raise QualityError if the face is unsuitable for enrolment/matching."""
        cfg = settings.FACELOCK
        x, y, w, h = face.box
        if min(w, h) < cfg["MIN_FACE_PX"]:
            raise QualityError("Face too small: move closer to the camera")
        if face.score < cfg["MIN_DETECTION_SCORE"]:
            raise QualityError("Face not clear enough")
        x0, y0 = max(x, 0), max(y, 0)
        crop = img[y0:y + h, x0:x + w]
        if crop.size == 0:
            raise QualityError("Face is outside the frame")
        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        if cv2.Laplacian(gray, cv2.CV_64F).var() < cfg["MIN_SHARPNESS"]:
            raise QualityError("Image is blurry: hold still")
        lo, hi = cfg["BRIGHTNESS_RANGE"]
        if not lo <= float(gray.mean()) <= hi:
            raise QualityError("Lighting is too dark or too bright")

    def single_face(self, img: np.ndarray, check_quality: bool = True) -> DetectedFace:
        faces = self.detect(img)
        if not faces:
            raise QualityError("No face found", "no_face")
        if len(faces) > 1:
            raise QualityError("More than one face in view", "multiple_faces")
        if check_quality:
            self.check_quality(img, faces[0])
        return faces[0]


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b))
