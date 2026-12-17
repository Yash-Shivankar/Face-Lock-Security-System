import pytest

from apps.organizations.models import Organization
from apps.verification.services import liveness_service as ls
from core.exceptions import FaceLockError


def test_turn_left_detected():
    assert ls.evaluate([0.0, 0.05, 0.1, 0.3], "left") == (True, "ok")


def test_wrong_direction_fails():
    assert ls.evaluate([0.0, -0.05, -0.3], "left")[0] is False


def test_static_photo_fails():
    ok, why = ls.evaluate([0.01, 0.02, 0.0, 0.03, 0.01], "right")
    assert not ok and why == "turn_not_detected"


def test_turn_before_neutral_fails():
    assert ls.evaluate([0.4, 0.4, 0.4], "left") == (False, "no_neutral_pose")


@pytest.mark.django_db
def test_challenge_single_use_and_org_bound():
    org = Organization.objects.create(name="A", slug="a")
    other = Organization.objects.create(name="B", slug="b")
    ch = ls.issue_challenge(org)
    with pytest.raises(FaceLockError):
        ls.consume_challenge(other, ch["challenge_id"])
    assert ls.consume_challenge(org, ch["challenge_id"]) == ch["direction"]
    with pytest.raises(FaceLockError):  # replay
        ls.consume_challenge(org, ch["challenge_id"])
