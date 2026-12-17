"""Measure how well the face engine separates people on YOUR photos, and suggest a threshold.

Usage:  backend\.venv\Scripts\python scripts\evaluate.py <folder>
Folder layout: one sub-folder per person (<folder>/alice/1.jpg, 2.jpg ...). Needs >= 2 people and
>= 2 photos for some. Prints genuine/impostor score ranges, FAR/FRR per threshold, and writes
docs/EVALUATION.md. Photos of real people should stay outside the repository.
"""
import itertools
import os
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django  # noqa: E402

django.setup()
from core.face_engine import FaceEngine  # noqa: E402


def main(folder: str) -> None:
    engine = FaceEngine.get()
    people: dict[str, list[np.ndarray]] = {}
    skipped = 0
    for person in sorted(Path(folder).iterdir()):
        if not person.is_dir():
            continue
        for p in sorted(person.glob("*")):
            img = cv2.imread(str(p))
            try:
                if img is None:
                    raise ValueError
                face = engine.single_face(img)
                people.setdefault(person.name, []).append(engine.embed(img, face))
            except Exception:
                skipped += 1
    genuine, impostor = [], []
    for name, embs in people.items():
        genuine += [float(a @ b) for a, b in itertools.combinations(embs, 2)]
    for (_, ea), (_, eb) in itertools.combinations(people.items(), 2):
        impostor += [float(a @ b) for a in ea for b in eb]
    if not genuine or not impostor:
        sys.exit("Need at least two people, and two usable photos for one of them.")
    g, i = np.array(genuine), np.array(impostor)
    lines = [
        "# Face engine evaluation", "",
        f"People: {len(people)}, usable photos: {sum(map(len, people.values()))}, rejected by quality gate: {skipped}",
        f"Genuine pairs: {len(g)}  (min {g.min():.3f}, median {np.median(g):.3f})",
        f"Impostor pairs: {len(i)}  (median {np.median(i):.3f}, max {i.max():.3f})", "",
        "| Threshold | False accept rate | False reject rate |", "|---|---|---|",
    ]
    for t in (0.363, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7):
        lines.append(f"| {t:.3f} | {(i >= t).mean():.2%} | {(g < t).mean():.2%} |")
    lines += ["", "Small samples give wide error bars: treat these as indicative, not as certification."]
    out = "\n".join(lines)
    print(out)
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "EVALUATION.md").write_text(out, encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
