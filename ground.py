from models import JobCard
import re

def _numbers_in(ad_text: str) -> set[int]:
    found = re.finditer(r"(\d[\d,]*)(k\b)?", ad_text, re.IGNORECASE)
    numbers = set()
    for match in found:
        clean = match.group(1).replace(",", "")
        number = int(clean)
        if match.group(2):
            number = number * 1000
        numbers.add(number)
    return numbers
        
def ground(card: JobCard, ad_text: str) -> tuple[JobCard, list[str]]:
    flags: list[str] = []
    kept = []
    if not card.is_job_ad:
        flags.append("NOT_A_JOB_AD")
    for skill in card.must_have_skills:
        if skill.lower() in ad_text.lower():
            kept.append(skill)
    if len(kept) < len(card.must_have_skills):
        flags.append("SKILL_NOT_IN_TEXT")
    card = card.model_copy(update={"must_have_skills": kept})
    numbers = _numbers_in(ad_text)
    if card.salary_min is not None and card.salary_min not in numbers:
        card = card.model_copy(update={"salary_min":None})
        flags.append("SALARY_NOT_IN_TEXT")
    if card.salary_max is not None and card.salary_max not in numbers:
        card = card.model_copy(update={"salary_max":None})
        if "SALARY_NOT_IN_TEXT" not in flags:
            flags.append("SALARY_NOT_IN_TEXT")
    return card, flags


