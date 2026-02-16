# backend/app/database/schemas/user_surveys/user_survey_model.py

"""
User survey models for the `user_surveys` collection.

This collection stores *historical* survey submissions for each user.
The `users` collection may point at the latest submission via `latest_survey_id`.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field, field_validator
from backend.app.database.schemas.users.user_model import PyObjectId, now_utc, ExperienceLevel

try:
    from bson import ObjectId
except Exception:
    ObjectId = None


class FitnessGoal(str, Enum):
    """
    Primary fitness goal selected by the user.
    """
    build_muscle = "Build muscle"
    tone_muscle = "Tone muscle"
    lose_weight = "Lose weight"


class WorkoutDurationMinutes(int, Enum):
    """
    Desired workout duration, stored as minutes for easier computation.
    """
    m30 = 30
    m60 = 60
    m90 = 90
    m120 = 120


class UserSurveyBase(BaseModel):
    """
    Shared fields for a user survey submission.
    """
    user_id: PyObjectId = Field(..., description="MongoDB ObjectId of the owning user")

    name: str = Field(..., min_length=1, max_length=120, description="User-provided name")
    experience_level: ExperienceLevel
    goal: FitnessGoal

    workout_duration_minutes: WorkoutDurationMinutes
    include_cardio: bool
    workout_days_per_week: int = Field(..., ge=2, le=6)

    version: int = Field(default=1, ge=1, description="Survey version for backward compatibility")
    source: Optional[str] = Field(
        default=None,
        max_length=64,
        description="Optional source tag, e.g. onboarding/settings_update",
    )

    model_config = {"extra": "forbid"}

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        """
        Trim whitespace and reject blank names.
        """
        normalized = value.strip()
        if not normalized:
            raise ValueError("name cannot be empty")
        return normalized

    @field_validator("user_id")
    @classmethod
    def validate_user_id(cls, value: Any) -> Any:
        """
        Ensure user_id is a valid ObjectId string when bson is available.
        """
        if value is None:
            raise ValueError("user_id cannot be None")

        if ObjectId is not None and isinstance(value, str) and not ObjectId.is_valid(value):
            raise ValueError(f"Invalid user_id ObjectId: {value}")
        return value


class UserSurveyCreate(UserSurveyBase):
    """
    Payload for creating a survey submission.
    """
    pass


class UserSurveyUpdate(BaseModel):
    """
    Payload for patching a survey submission (rare, but supported).
    Everything optional for PATCH partial updates.
    """
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    experience_level: Optional[ExperienceLevel] = None
    goal: Optional[FitnessGoal] = None

    workout_duration_minutes: Optional[WorkoutDurationMinutes] = None
    include_cardio: Optional[bool] = None
    workout_days_per_week: Optional[int] = Field(default=None, ge=2, le=6)

    version: Optional[int] = Field(default=None, ge=1)
    source: Optional[str] = Field(default=None, max_length=64)

    model_config = {"extra": "forbid"}

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            raise ValueError("name cannot be empty")
        return normalized


class UserSurveyInDB(UserSurveyBase):
    """
    Representation of a MongoDB user survey document.

    `_id` is stored as ObjectId in Mongo, but represented as a string in the API.
    """
    id: PyObjectId = Field(alias="_id")

    created_at: datetime = Field(default_factory=now_utc)
    updated_at: datetime = Field(default_factory=now_utc)

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "extra": "forbid",
        "json_encoders": {
            datetime: lambda dt: dt.isoformat(),
        },
    }


class UserSurveyPublic(BaseModel):
    """
    What the API returns to the client.
    """
    id: str
    user_id: str

    name: str
    experience_level: ExperienceLevel
    goal: FitnessGoal

    workout_duration_minutes: int
    include_cardio: bool
    workout_days_per_week: int

    version: int
    source: Optional[str] = None

    created_at: datetime
    updated_at: datetime

    model_config = {"extra": "forbid"}

    @classmethod
    def from_db(cls, survey: UserSurveyInDB) -> "UserSurveyPublic":
        """
        Convert DB model to public model, ensuring ids are strings.
        """
        return cls(
            id=str(survey.id),
            user_id=str(survey.user_id),
            name=survey.name,
            experience_level=survey.experience_level,
            goal=survey.goal,
            workout_duration_minutes=int(survey.workout_duration_minutes),
            include_cardio=survey.include_cardio,
            workout_days_per_week=survey.workout_days_per_week,
            version=survey.version,
            source=survey.source,
            created_at=survey.created_at,
            updated_at=survey.updated_at,
        )