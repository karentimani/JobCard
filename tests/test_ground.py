"""Grounding: the model proposes, ground.py checks against the ad (ground.py).

test-list.md lines covered here:
  - A skill the ad never mentions is dropped from must_have_skills.
  - A salary of 120000 is dropped and flagged when the ad never mentions it.
  - A "$120k" in the ad grounds a salary_min of 120000.
  - An ad the model marks is_job_ad=false gets the flag NOT_A_JOB_AD.

ground.py is empty at first, so these start RED with "cannot import name
'ground'": that is the right reason. `ground` is imported inside the helper so
one missing function fails these tests one by one, not the whole file at once.
"""
from models import JobCard


def _ground(card_dict, ad_text):
    from ground import ground

    return ground(JobCard(**card_dict), ad_text)


def test_a_skill_the_ad_never_mentions_is_dropped(make_card):
    card = make_card(must_have_skills=["Python", "Kubernetes"])
    result, flags = _ground(card, "We need an engineer who knows Python.")
    assert result.must_have_skills == ["Python"]
    assert "SKILL_NOT_IN_TEXT" in flags


def test_a_salary_the_ad_never_mentions_is_dropped_and_flagged(make_card):
    card = make_card(salary_min=120000, salary_max=None)
    result, flags = _ground(card, "Great team. Competitive salary.")
    assert result.salary_min is None
    assert "SALARY_NOT_IN_TEXT" in flags


def test_120k_in_the_ad_grounds_a_salary_min_of_120000(make_card):
    card = make_card(salary_min=120000, salary_max=None)
    result, flags = _ground(card, "Salary: $120k per year.")
    assert result.salary_min == 120000
    assert "SALARY_NOT_IN_TEXT" not in flags


def test_an_ad_marked_not_a_job_ad_gets_the_not_a_job_ad_flag(make_card):
    card = make_card(
        is_job_ad=False,
        title="",
        seniority="unknown",
        work_mode="unknown",
        salary_min=None,
        salary_max=None,
        currency=None,
        years_experience=None,
        must_have_skills=[],
    )
    _, flags = _ground(card, "Five tips for writing better emails.")
    assert "NOT_A_JOB_AD" in flags

def test_two_invented_salaries_are_both_dropped_and_flagged_once(make_card):
    card = make_card(salary_min=5000, salary_max=6000)
    result, flags = _ground(card, "Great team. Competitive pay.")
    assert result.salary_min is None
    assert result.salary_max is None
    assert flags.count("SALARY_NOT_IN_TEXT") == 1