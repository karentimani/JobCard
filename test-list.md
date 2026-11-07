'''markdown
- A skill the ad never mentions is dropped from must_have_skills 
- A confidence of 1.7 is rejected.
- A card with an extra field the schema doesn't have is rejected.
- A salary of 120000 is dropped and flagged when the ad never mentions it.
- A "$120k" in the ad grounds a salary_min of 120000.
- When the repair call also returns bad output, the result is REPAIR_EXHAUSTED and runs.jsonl has a line with that code.
- When a repair happens, the cost adds up both calls.
- An ad the model marks is_job_ad=false produces no card and the code NOT_A_JOB_AD.
'''