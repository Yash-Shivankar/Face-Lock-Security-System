import time

from apps.passes.utils import qr_token


def test_roundtrip():
    t = qr_token.make_token(7, "ab" * 16, int(time.time()) + 100)
    assert qr_token.parse_token(t) == (7, "ab" * 16)


def test_tampered_member_id_rejected():
    t = qr_token.make_token(7, "ab" * 16, int(time.time()) + 100).split(".")
    t[1] = "8"
    assert qr_token.parse_token(".".join(t)) is None


def test_expired_rejected():
    assert qr_token.parse_token(qr_token.make_token(7, "ab" * 16, int(time.time()) - 5)) is None


def test_garbage_rejected():
    for bad in ["", "FL1", "x.y.z", "FL1.1.2.3.4", None]:
        assert qr_token.parse_token(bad) is None
