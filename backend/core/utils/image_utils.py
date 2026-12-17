"""Decode images sent by the browser (base64 data URLs / raw base64)."""
import base64
import binascii

import cv2
import numpy as np

from core.exceptions import FaceLockError

MAX_IMAGE_BYTES = 6 * 1024 * 1024


def decode_image(b64: str) -> np.ndarray:
    if not isinstance(b64, str) or not b64:
        raise FaceLockError("Image missing", "bad_image")
    if "," in b64[:100]:
        b64 = b64.split(",", 1)[1]
    try:
        raw = base64.b64decode(b64, validate=False)
    except (binascii.Error, ValueError) as exc:
        raise FaceLockError("Image is not valid base64", "bad_image") from exc
    if len(raw) > MAX_IMAGE_BYTES:
        raise FaceLockError("Image too large", "bad_image")
    img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise FaceLockError("Could not decode image", "bad_image")
    h, w = img.shape[:2]
    if max(h, w) > 1280:  # keep CPU cost bounded
        scale = 1280 / max(h, w)
        img = cv2.resize(img, (int(w * scale), int(h * scale)))
    return img
