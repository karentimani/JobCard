"""The contract: output the schema must reject (models.py).

test-list.md lines covered here:
  - A confidence of 1.7 is rejected.
  - A card with an extra field the schema doesn't have is rejected.
"""
import pytest
from pydantic import ValidationError

from models import JobCard


def test_a_valid_card_is_accepted(make_card):
    # Sanity check: if this fails, the two rejection tests below would be
    # failing for the wrong reason (a bad starting card, not the rule).
    card = JobCard(**make_card())
    assert card.title == "Backend Engineer (Python)"


def test_a_confidence_of_1_7_is_rejected(make_card):
    with pytest.raises(ValidationError):
        JobCard(**make_card(confidence=1.7))


def test_a_card_with_an_extra_field_is_rejected(make_card):
    with pytest.raises(ValidationError):
        JobCard(**make_card(vibe="great"))
