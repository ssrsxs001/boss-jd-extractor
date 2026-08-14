from dataclasses import dataclass, field, asdict
from typing import List


@dataclass
class JobInfo:
    intent_id: str = ""
    title: str = ""
    company: str = ""
    company_type: str = ""
    city: str = ""
    salary: str = ""
    experience: str = ""
    education: str = ""
    industry: str = ""
    tags: List[str] = field(default_factory=list)
    job_desc: str = ""
    responsibilities: str = ""
    requirements: str = ""
    welfare: str = ""
    employment_type: str = ""
    url: str = ""
    source: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "JobInfo":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
