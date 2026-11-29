- A skill the ad never mentions is dropped from must_have_skills 
- A confidence of 1.7 is rejected.
- A card with an extra field the schema doesn't have is rejected.
- A salary of 120000 is dropped and flagged when the ad never mentions it.
- A "$120k" in the ad grounds a salary_min of 120000.
- When the repair call also returns bad output, the result is REPAIR_EXHAUSTED and runs.jsonl has a line with that code.
- When a repair happens, the cost adds up both calls.
- An ad the model marks is_job_ad=false produces no card and the code NOT_A_JOB_AD.
- When the first answer is malformed and the second is valid, the card is returned.
- When the provider is rate limited, there is only one model call.
- When a call fails, runs.jsonl has a job.failed line with the code.
- The user message contains <ad> and </ad> around the ad text.
- When both salaries are invented, both are dropped and the flag appears once

## Match score
(In these tests, me = skills Python and SQL, target seniority junior.)

- When all of the card's skills are in my skills and the seniority matches, the score is 100 (the cap).
- When the card has no skills and the seniority is junior, the score is 20.
- When the card has no skills and the seniority is mid, the score is 0.
- When the card has Python and Docker and the seniority is mid, the score is 50.
- When the card has "python" in lowercase and Docker and the seniority is mid, the score is 50 (capital letters don't matter).
- When the card has Python and Docker and the seniority is unknown, the score is 50 (unknown gives no seniority points).
- When the card has Docker and Kubernetes and the seniority is mid, the score is 0.
- When the card has Python, SQL and Docker and the seniority is mid, the score is 66 (rounded down).
- When the card has no skills and the seniority is unknown, the score is 0.
- The score is a whole number (an int), not a float.
