from django.db import models


class CardDesign(models.Model):
    """How one tenant's ID cards look. One row per organization or personal account.

    Only presentation lives here. The signed QR code is not configurable on purpose
    (see utils/card_renderer.py), so no design can make a card unreadable to the scanner.
    """

    class Template(models.TextChoices):
        CLASSIC = "classic", "Classic (header band)"
        MODERN = "modern", "Modern (side band)"
        MINIMAL = "minimal", "Minimal (clean, thin accent)"
        BOLD = "bold", "Bold (full colour)"

    organization = models.OneToOneField("organizations.Organization", on_delete=models.CASCADE, related_name="card_design")
    template = models.CharField(max_length=10, choices=Template.choices, default=Template.CLASSIC)
    primary_color = models.CharField(max_length=7, default="#111827")
    accent_color = models.CharField(max_length=7, default="#2563eb")
    background_color = models.CharField(max_length=7, default="#ffffff")
    text_color = models.CharField(max_length=7, default="#111827")
    header_text = models.CharField(max_length=60, blank=True, help_text="Blank = organization name")
    card_title = models.CharField(max_length=30, default="ENTRY PASS")
    footer_text = models.CharField(max_length=120, default="Show this card and look at the camera. Do not share it.")
    show_org_name = models.BooleanField(default=True)
    show_photo = models.BooleanField(default=True)
    show_member_no = models.BooleanField(default=True)
    show_expiry = models.BooleanField(default=True)
    show_back = models.BooleanField(default=False)
    back_text = models.CharField(max_length=300, blank=True)
    # Logo is re-encoded to a small PNG on upload and kept in the database: no media storage to configure or leak.
    logo_png = models.BinaryField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
