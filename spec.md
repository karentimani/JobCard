# spec.md: match score

## What it does
`match(card, me)` returns an integer from 0 to 100. No model call.

- **Input:** `card` is a validated `JobCard`. `me` is the dict loaded from `me.yaml`, with `skills` (a list) and `target_seniority`.
- **Output:** one whole number from 0 to 100.
- **How the score is computed:**
  - **Skills:** the share of the card's `must_have_skills` that also appear in `me["skills"]`, as a percentage (0 to 100).
  - **Seniority:** add 20 points if the card's seniority equals `me["target_seniority"]`.
  - The final score is capped at 100.
- `main.py` only calls `match` for cards where `is_job_ad` is true.

## Edge cases
- A card with no `must_have_skills`: the skills part is 0, so the score is the seniority points alone (20 if matched, otherwise 0).
- Skill comparison is case-insensitive ("postgresql" matches "PostgreSQL").
- A card whose seniority is `unknown`: no seniority points, so the score is the skills part alone.
- A card with no `must_have_skills` and seniority `unknown`: the score is 0.
- A card with must-have skills where none match: the skills part is 0.

## Open decisions
- **Does seniority `unknown` count as a match?** No. The ad doesn't say, so no points are given.
- **How is the skills percentage rounded?** Down, to a whole number. 2 matching skills out of 3 is 66, not 67.
- **Does different wording count as the same skill** ("Postgres" and "PostgreSQL", "LLM APIs" and "LLM Integration", "sklearn" and "Scikit-learn")? No. Only the same name matches, ignoring capital letters. No synonym list for now.

## Done when
- `tests/test_match.py` passes.
- Every other test gives the same result as before.
- `match.py` does not import `llm`.
- The `match` column appears in the table in `main.py`.