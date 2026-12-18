import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ResumeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    text_content: str = Field(min_length=1, max_length=50_000)

    @field_validator("title", "text_content")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("must not be blank")
        return v


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    text_content: str


class JdMatchRequest(BaseModel):
    resume_id: uuid.UUID
    job_description: str = Field(min_length=1, max_length=50_000)


class KeywordHit(BaseModel):
    keyword: str
    count: int  # how often the job description uses it
    weight: int  # importance: count, tripled for known skills


class RoleHit(BaseModel):
    keyword: str
    count: int
    matched: bool


class JdMatchResult(BaseModel):
    score: int  # 0-100
    matched: list[KeywordHit]
    missing: list[KeywordHit]
    roles: list[RoleHit]  # low-signal role words; shown separately, not scored
