import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.resume import Resume


class ResumeNotFound(Exception):
    pass


def list_resumes(db: Session, user_id: uuid.UUID) -> list[Resume]:
    return list(db.scalars(select(Resume).where(Resume.user_id == user_id).order_by(Resume.title, Resume.id)))


def create_resume(db: Session, user_id: uuid.UUID, title: str, text_content: str) -> Resume:
    resume = Resume(user_id=user_id, title=title, text_content=text_content)
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume


def get_owned(db: Session, user_id: uuid.UUID, resume_id: uuid.UUID) -> Resume:
    resume = db.scalar(select(Resume).where(Resume.id == resume_id, Resume.user_id == user_id))
    if resume is None:
        raise ResumeNotFound
    return resume


def delete_resume(db: Session, user_id: uuid.UUID, resume_id: uuid.UUID) -> None:
    db.delete(get_owned(db, user_id, resume_id))
    db.commit()
