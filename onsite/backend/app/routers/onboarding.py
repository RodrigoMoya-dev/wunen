"""Onboarding: el perfil del usuario (reemplaza al perfil.md de self-hosted, por usuario).

Todo se filtra por `current_user.id`: cada usuario solo ve y edita su propio perfil.
"""
import json
import os
import sys

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from db import get_db                    # noqa: E402
from models import User, Profile         # noqa: E402
from app.deps import get_current_user    # noqa: E402

router = APIRouter(prefix="/api/onboarding", tags=["onboarding"])


class ProfileIn(BaseModel):
    field: str = ""
    role_target: str = ""
    years_experience: str = ""
    location: str = ""
    modality: str = ""
    salary_expectation: str = ""
    data: dict = {}
    cv_text: str = ""


class ProfileOut(ProfileIn):
    completed: bool


def _get_or_create(db: Session, user_id: int) -> Profile:
    prof = db.query(Profile).filter(Profile.user_id == user_id).first()
    if prof is None:
        prof = Profile(user_id=user_id)
        db.add(prof)
        db.flush()
    return prof


def _to_out(prof: Profile) -> ProfileOut:
    completed = bool(prof.field and prof.role_target and (prof.cv_text or prof.data_json != "{}"))
    return ProfileOut(
        field=prof.field, role_target=prof.role_target, years_experience=prof.years_experience,
        location=prof.location, modality=prof.modality, salary_expectation=prof.salary_expectation,
        data=json.loads(prof.data_json or "{}"), cv_text=prof.cv_text, completed=completed,
    )


@router.get("/profile", response_model=ProfileOut)
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _to_out(_get_or_create(db, user.id))


@router.post("/profile", response_model=ProfileOut)
def save_profile(data: ProfileIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prof = _get_or_create(db, user.id)
    prof.field = data.field
    prof.role_target = data.role_target
    prof.years_experience = data.years_experience
    prof.location = data.location
    prof.modality = data.modality
    prof.salary_expectation = data.salary_expectation
    prof.data_json = json.dumps(data.data, ensure_ascii=False)
    prof.cv_text = data.cv_text
    db.commit()
    return _to_out(prof)
