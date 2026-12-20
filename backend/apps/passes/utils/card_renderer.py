"""Draw an ID card (CR80 proportions) from a CardDesign, with a signed QR code.

Everything about the look is configurable *except* the QR: it is always dark-on-white
inside its own white panel, always the same size and position, and never covered by a
band or the logo. Scanners therefore keep working whatever colours a tenant picks.
"""
import io

import segno
from PIL import Image, ImageDraw, ImageFont

from apps.passes.utils.card_design import hex_to_rgb, luminance, readable_on

W, H = 1012, 638
QR_PANEL = (W - 340, 140, W - 20, 460)  # fixed white panel; the QR is centred in it
QR_TARGET = 300


def _font(size: int):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # very old Pillow
        return ImageFont.load_default()


def _fit(d, text: str, max_w: int, size: int, min_size: int = 18):
    """Largest font (down to min_size) that fits max_w, so long names never run under the QR."""
    while size > min_size and d.textlength(text, font=_font(size)) > max_w:
        size -= 2
    font = _font(size)
    if d.textlength(text, font=font) > max_w:  # still too long at the minimum: cut with an ellipsis
        while text and d.textlength(text + "…", font=font) > max_w:
            text = text[:-1]
        text += "…"
    return text, font


def _wrap(d, text: str, font, max_w: int) -> list[str]:
    lines: list[str] = []
    for para in text.splitlines() or [""]:
        line = ""
        for word in para.split():
            trial = f"{line} {word}".strip()
            if d.textlength(trial, font=font) <= max_w:
                line = trial
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return lines


def _body_text(design, bg) -> tuple[int, int, int]:
    """The chosen text colour, unless it would be hard to read on this background."""
    chosen = hex_to_rgb(design.text_color)
    return chosen if abs(luminance(chosen) - luminance(bg)) > 0.35 else readable_on("#%02x%02x%02x" % bg)


def _muted(fg, bg):
    return tuple(int(f * 0.6 + b * 0.4) for f, b in zip(fg, bg, strict=True))


def _chrome(img, d, design, org_name: str):
    """Background, bands and header. Returns (left x for content, body colour, muted colour)."""
    primary, accent = hex_to_rgb(design.primary_color), hex_to_rgb(design.accent_color)
    t = design.template
    bg = primary if t == "bold" else hex_to_rgb(design.background_color)
    d.rectangle([0, 0, W, H], fill=bg)
    x0, header_fg = 40, _body_text(design, bg)
    if t == "classic":
        d.rectangle([0, 0, W, 120], fill=primary)
        d.rectangle([0, 120, W, 126], fill=accent)
        d.rectangle([0, H - 14, W, H], fill=accent)
        header_fg = readable_on(design.primary_color)
    elif t == "modern":
        d.rectangle([0, 0, 90, H], fill=primary)
        d.rectangle([90, 0, 100, H], fill=accent)
        x0 = 140
    elif t == "minimal":
        d.rectangle([40, 112, W - 40, 116], fill=accent)
    elif t == "bold":
        d.rectangle([0, H - 20, W, H], fill=accent)
        header_fg = readable_on(design.primary_color)
    body = readable_on(design.primary_color) if t == "bold" else _body_text(design, bg)

    x = x0
    if design.logo_png:
        logo = Image.open(io.BytesIO(bytes(design.logo_png))).convert("RGBA")
        logo.thumbnail((220, 80))
        img.paste(logo, (x, 20 + (80 - logo.height) // 2), logo)
        x += logo.width + 20
    title_w = 0
    if design.card_title:
        title_w = int(d.textlength(design.card_title, font=_font(30)))
        under = primary if t == "classic" else bg
        d.text((W - 40 - title_w, 44), design.card_title, fill=_muted(header_fg, under), font=_font(30))
    name = (design.header_text or org_name) if design.show_org_name else ""
    if name:
        text, font = _fit(d, name.upper(), W - 40 - title_w - 30 - x, 46, 26)
        d.text((x, 34), text, fill=header_fg, font=font)
    return x0, body, _muted(body, bg)


def render_card(design, org_name: str, member_name: str, member_no: str, token: str, expires: str,
                portrait: Image.Image | None = None) -> bytes:
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    x0, body, muted = _chrome(img, d, design, org_name)

    text_x = x0
    if design.show_photo:
        # The side-band template has less width, so its photo is smaller; the text then still clears the QR.
        pw, ph = (200, 256) if design.template == "modern" else (260, 320)
        if portrait is not None:
            img.paste(portrait.convert("RGB").resize((pw, ph)), (x0, 170))
        else:
            d.rectangle([x0, 170, x0 + pw, 170 + ph], outline=muted, width=3)
            d.text((x0 + pw // 2 - 50, 170 + ph // 2 - 18), "PHOTO", fill=muted, font=_font(36))
        text_x = x0 + pw + 40
    max_w = QR_PANEL[0] - 30 - text_x
    text, font = _fit(d, member_name, max_w, 48)
    d.text((text_x, 190), text, fill=body, font=font)
    y = 260
    if design.show_member_no:
        no, nfont = _fit(d, f"Member No: {member_no}", max_w, 34)
        d.text((text_x, y), no, fill=muted, font=nfont)
        y += 50
    if design.show_expiry:
        exp, efont = _fit(d, f"Valid until: {expires}", max_w, 30)
        d.text((text_x, y), exp, fill=muted, font=efont)

    # --- the QR: fixed, high-contrast, untouched by the design ---
    d.rectangle(QR_PANEL, fill="white")
    qr = segno.make(token, error="m")
    modules = qr.symbol_size(scale=1, border=2)[0]
    scale = max(3, QR_TARGET // modules)
    buf = io.BytesIO()
    qr.save(buf, kind="png", scale=scale, border=2, dark="black", light="white")
    qr_img = Image.open(buf).convert("RGB")
    px = QR_PANEL[0] + (QR_PANEL[2] - QR_PANEL[0] - qr_img.width) // 2
    py = QR_PANEL[1] + (QR_PANEL[3] - QR_PANEL[1] - qr_img.height) // 2
    img.paste(qr_img, (px, py))

    if design.footer_text:
        foot, ffont = _fit(d, design.footer_text, W - x0 - 60, 26, 16)
        d.text((x0, H - 70), foot, fill=muted, font=ffont)
    return _png(img)


def render_back(design, org_name: str) -> bytes:
    """Reverse side: free text (rules, contact, return address). No QR, so nothing to keep intact."""
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    x0, body, muted = _chrome(img, d, design, org_name)
    font = _font(34)
    y = 190
    for line in _wrap(d, design.back_text or "If found, please return to the issuing organization.", font, W - x0 - 60)[:10]:
        d.text((x0, y), line, fill=body, font=font)
        y += 48
    return _png(img)


def _png(img: Image.Image) -> bytes:
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()
