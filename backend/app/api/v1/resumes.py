import uuid

from fastapi import APIRouter, HTTPException, Response, status

from app.core.deps import CurrentUser, DbSession
from app.models.resume import Resume
from app.schemas.resume import JdMatchRequest, JdMatchResult, ResumeCreate, ResumeOut
from app.services import jd_match
from app.services import resumes as svc

router = APIRouter(tags=["resumes"])


@router.get("/resumes", response_model=list[ResumeOut])
def list_resumes(db: DbSession, user: CurrentUser) -> list[Resume]:
    return svc.list_resumes(db, user.id)


@router.post("/resumes", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
def create_resume(body: ResumeCreate, db: DbSession, user: CurrentUser) -> Resume:
    return svc.create_resume(db, user.id, body.title, body.text_content)


@router.delete("/resumes/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(resume_id: uuid.UUID, db: DbSession, user: CurrentUser) -> Response:
    try:
        svc.delete_resume(db, user.id, resume_id)
    except svc.ResumeNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resume not found") from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/jd-match", response_model=JdMatchResult)
def jd_match_endpoint(body: JdMatchRequest, db: DbSession, user: CurrentUser) -> dict:
    try:
        resume = svc.get_owned(db, user.id, body.resume_id)
    except svc.ResumeNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resume not found") from None
    return jd_match.match(resume.text_content, body.job_description)
