"""Passive (single-frame) spoof signals. No extra model and no extra user action.

What it looks for: a face re-photographed from a phone/monitor shows *moire*, a regular grid of pixels beating against
the camera sensor, which appears as isolated sharp peaks in the image's frequency spectrum. A real face has a smooth
spectrum with no such peaks.

Honest limits (also in docs/SECURITY.md): this is a heuristic, not a trained presentation-attack detector. It misses
printed photos, high-resolution screens held far away, masks and deepfakes, and heavy JPEG blocking can raise false
alarms. It is therefore an *extra signal on top of* the active head-turn challenge, off by default for denial
(`FACELOCK_PASSIVE_LIVENESS=log` only records the score). Thresholds were set on synthetic data; calibrate them with
a real spoof set (print, phone, monitor) before relying on `enforce`.
"""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

SIZE = 128
BAND = (0.30, 0.90)  # fraction of the maximum spatial frequency that is examined (skips lighting / face shape)
PEAK_LIMIT = 60.0  # peak-to-median spectral power; measured noise-only faces stay below ~25


@dataclass
class PassiveResult:
    moire_peak: float
    suspicious: bool


def _crop(img: np.ndarray, box: tuple[int, int, int, int]) -> np.ndarray:
    x, y, w, h = box
    pad = int(0.1 * max(w, h))
    x0, y0 = max(x - pad, 0), max(y - pad, 0)
    return img[y0:y + h + pad, x0:x + w + pad]


def moire_peak(gray: np.ndarray) -> float:
    g = cv2.resize(gray, (SIZE, SIZE), interpolation=cv2.INTER_AREA).astype(np.float32)
    g -= g.mean()
    g *= np.outer(np.hanning(SIZE), np.hanning(SIZE)).astype(np.float32)  # window: avoids edge-leak streaks
    power = np.abs(np.fft.fftshift(np.fft.fft2(g))) ** 2
    yy, xx = np.indices(power.shape)
    r = np.hypot(yy - SIZE / 2, xx - SIZE / 2) / (SIZE / 2)
    band = power[(r >= BAND[0]) & (r <= BAND[1])]
    return float(band.max() / (np.median(band) + 1e-9))


def analyze(img: np.ndarray, box: tuple[int, int, int, int]) -> PassiveResult:
    crop = _crop(img, box)
    if crop.size == 0:
        return PassiveResult(0.0, False)
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    peak = moire_peak(gray)
    return PassiveResult(round(peak, 1), peak > PEAK_LIMIT)
