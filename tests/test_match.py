
from models import JobCard

ME = {"skills": ["Python", "SQL"], "target_seniority": "junior"}


def _match(card_dict):
    from match import match

    return match(JobCard(**card_dict), ME)


def test_all_skills_match_and_seniority_matches_gives_100_the_cap(make_card):
    card = make_card(must_have_skills=["Python", "SQL"], seniority="junior")
    assert _match(card) == 100 


def test_no_skills_and_junior_seniority_gives_20(make_card):
    card = make_card(must_have_skills=[], seniority="junior")
    assert _match(card) == 20


def test_no_skills_and_mid_seniority_gives_0(make_card):
    card = make_card(must_have_skills=[], seniority="mid")
    assert _match(card) == 0


def test_python_and_docker_with_mid_seniority_gives_50(make_card):
    card = make_card(must_have_skills=["Python", "Docker"], seniority="mid")
    assert _match(card) == 50  # 1 of 2 skills, no seniority points


def test_capital_letters_do_not_matter(make_card):
    card = make_card(must_have_skills=["python", "Docker"], seniority="mid")
    assert _match(card) == 50


def test_unknown_seniority_gives_no_seniority_points(make_card):
    card = make_card(must_have_skills=["Python", "Docker"], seniority="unknown")
    assert _match(card) == 50


def test_skills_present_but_none_match_gives_0(make_card):
    card = make_card(must_have_skills=["Docker", "Kubernetes"], seniority="mid")
    assert _match(card) == 0


def test_two_of_three_skills_is_66_rounded_down(make_card):
    card = make_card(must_have_skills=["Python", "SQL", "Docker"], seniority="mid")
    assert _match(card) == 66  # 66.67 rounded down


def test_no_skills_and_unknown_seniority_gives_0(make_card):
    card = make_card(must_have_skills=[], seniority="unknown")
    assert _match(card) == 0


def test_the_score_is_a_whole_number(make_card):
    card = make_card(must_have_skills=["Python", "SQL", "Docker"], seniority="mid")
    assert type(_match(card)) is int
