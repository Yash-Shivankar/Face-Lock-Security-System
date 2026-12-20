import numpy as np

from core.passive_liveness import PEAK_LIMIT, analyze, moire_peak


def _face_like(seed: int, size: int = 200) -> np.ndarray:
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size]
    return 120 + 60 * np.exp(-((x - 100) ** 2 + (y - 100) ** 2) / 4000) + rng.normal(0, 6, (size, size)), x


def test_natural_faces_are_not_flagged():
    for seed in range(15):
        face, _ = _face_like(seed)
        assert moire_peak(face.astype(np.float32)) < PEAK_LIMIT


def test_screen_like_grid_is_flagged():
    face, x = _face_like(1)
    for period in (6, 8):
        spoof = np.clip(face + 10 * np.sin(2 * np.pi * x / period), 0, 255).astype(np.uint8)
        bgr = np.dstack([spoof] * 3)
        assert analyze(bgr, (0, 0, 200, 200)).suspicious


def test_empty_crop_is_safe():
    assert analyze(np.zeros((10, 10, 3), np.uint8), (50, 50, 5, 5)).suspicious is False
