"""Download the two ONNX models (YuNet detector, SFace recogniser) from the OpenCV Zoo."""
import sys
import urllib.request
from pathlib import Path

BASE = "https://github.com/opencv/opencv_zoo/raw/main/models"
FILES = {
    "face_detection_yunet_2023mar.onnx": f"{BASE}/face_detection_yunet/face_detection_yunet_2023mar.onnx",
    "face_recognition_sface_2021dec.onnx": f"{BASE}/face_recognition_sface/face_recognition_sface_2021dec.onnx",
}
dest = Path(__file__).resolve().parent.parent / "backend" / "models_onnx"
dest.mkdir(parents=True, exist_ok=True)
for name, url in FILES.items():
    target = dest / name
    if target.exists() and target.stat().st_size > 100_000:
        print("have", name)
        continue
    print("downloading", name)
    urllib.request.urlretrieve(url, target)
print("done", file=sys.stderr)
