"""Draw an organization-branded ID card (CR80 proportions) with a signed QR code."""
import io

import segno
from PIL import Image, ImageDraw, ImageFont

W, H = 1012, 638


def _font(size: int):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # very old Pillow
        return ImageFont.load_default()


def render_card(org_name: str, member_name: str, member_no: str, token: str, expires: str,
                portrait: Image.Image | None = None) -> bytes:
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 120], fill=(17, 24, 39))
    d.text((40, 36), org_name.upper(), fill="white", font=_font(46))
    d.text((W - 260, 44), "ENTRY PASS", fill=(156, 163, 175), font=_font(30))

    if portrait is not None:
        p = portrait.convert("RGB").resize((260, 320))
        img.paste(p, (40, 170))
    else:
        d.rectangle([40, 170, 300, 490], outline=(209, 213, 219), width=3)
        d.text((95, 315), "PHOTO", fill=(156, 163, 175), font=_font(36))

    d.text((340, 190), member_name, fill=(17, 24, 39), font=_font(48))
    d.text((340, 260), f"Member No: {member_no}", fill=(55, 65, 81), font=_font(34))
    d.text((340, 310), f"Valid until: {expires}", fill=(55, 65, 81), font=_font(30))

    qr = segno.make(token, error="m")
    buf = io.BytesIO()
    qr.save(buf, kind="png", scale=6, border=2)
    qr_img = Image.open(buf).convert("RGB").resize((250, 250))
    img.paste(qr_img, (W - 290, 160))
    d.text((40, H - 70), "Show this card and look at the camera. Do not share it.", fill=(107, 114, 128), font=_font(26))

    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()
