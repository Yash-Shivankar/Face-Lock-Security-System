"""Validation and image handling for card designs (kept separate from rendering)."""
import io
import re

from PIL import Image, UnidentifiedImageError

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
MAX_LOGO_BYTES = 2 * 1024 * 1024
LOGO_BOX = (400, 200)


def is_hex(value: str) -> bool:
    return bool(HEX.match(value or ""))


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def luminance(rgb) -> float:
    r, g, b = (c / 255 for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def readable_on(background_hex: str) -> tuple[int, int, int]:
    """Black or white, whichever reads better on the colour, so a bad colour choice cannot hide the text."""
    return (17, 24, 39) if luminance(hex_to_rgb(background_hex)) > 0.55 else (255, 255, 255)


def normalise_logo(raw: bytes) -> bytes:
    """Accept PNG/JPEG/WebP only, re-encode to a bounded PNG (strips metadata and any embedded payload)."""
    if len(raw) > MAX_LOGO_BYTES:
        raise ValueError("Logo must be 2 MB or smaller")
    try:
        img = Image.open(io.BytesIO(raw))
        if img.format not in {"PNG", "JPEG", "WEBP"}:
            raise ValueError("Logo must be a PNG, JPEG or WebP image")
        img = img.convert("RGBA")
    except (UnidentifiedImageError, OSError):
        raise ValueError("That file is not a readable image") from None
    img.thumbnail(LOGO_BOX)
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()
