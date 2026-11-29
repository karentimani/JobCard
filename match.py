from models import JobCard

def match(card:JobCard, me:dict) -> int:
    score = 0
    if card.seniority.lower() == me["target_seniority"].lower() and card.seniority != "unknown":
        score += 20
    skills = card.must_have_skills
    if skills:
        mine = {s.lower() for s in me["skills"]}
        matched = 0
        for skill in skills:
            if skill.lower() in mine:
                matched +=1
        score += 100 * matched // len(skills)
    return min(100, score)

