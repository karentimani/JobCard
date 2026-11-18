from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class JobCard(BaseModel):
    model_config = ConfigDict(extra="forbid")
    is_job_ad: bool
    title: str
    seniority: Literal["junior", "mid", "senior","unknown"]
    work_mode: Literal["hybrid","remote","onsite","unknown"]
    salary_min: int|None
    salary_max: int|None
    currency: str|None
    years_experience: int|None
    must_have_skills: list[str] = Field(max_length=8)
    confidence:float = Field(ge=0, le=1)
