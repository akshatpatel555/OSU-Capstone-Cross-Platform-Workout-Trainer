# backend/app/database/schemas/user_plans/user_plan_model.py

"""
user_plan_model.py

Pydantic models for the `user_plans` MongoDB collection.

A `user_plans` document represents the specific plan instance a user is following.
It is usually derived from a workout template (ex: "4day_upper_lower_split") and a
survey submission, but may include user-specific overrides and swaps.

Design goals:
- Keep the "template" data in `workout_templates` and store only references here.
- Store only differences from the template in `overrides` to avoid duplication.
- Use Mongo ObjectIds for user-owned document references (user_id, survey_id).
- Keep API payloads JSON-friendly (ObjectIds are represented as strings).
"""
from __future__ import annotations
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator
from backend.app.database.schemas.users.user_model import PyObjectId, now_utc

try:
    from bson import ObjectId
except Exception:
    ObjectId = None


class PlanStatus(str, Enum):
    """
    High-level status for a user's plan instance.
    """
    active = "active"
    paused = "paused"
    completed = "completed"
    abandoned = "abandoned"


class PlanSwap(BaseModel):
    """
    Represents a user-initiated exercise swap.

    Example:
        Swap "pull_up" -> "lat_pulldown"
    """
    from_exercise_id: str = Field(..., min_length=1)
    to_exercise_id: str = Field(..., min_length=1)

    model_config = {"extra": "forbid"}


class PlanProgress(BaseModel):
    """
    Tracks completion/progress for a plan instance.

    Keep this simple at first. You can expand later as you build workout sessions.
    """
    total_workouts_completed: int = Field(default=0, ge=0)
    total_workouts_planned: Optional[int] = Field(default=None, ge=0)
    percent_complete: Optional[float] = Field(default=None, ge=0, le=100)

    model_config = {"extra": "forbid"}


class PlanOverrides(BaseModel):
    """
    Stores only what differs from the template plan.

    You can keep this loose/flexible early on, and tighten it later once
    you decide exactly what can be overridden.

    Common uses:
    - set/rep changes for specific exercises
    - schedule tweaks (move days around)
    """
    data: Dict[str, Any] = Field(default_factory=dict)

    model_config = {"extra": "forbid"}


class UserPlanBase(BaseModel):
    """
    Shared fields for a user's plan instance.
    """
    user_id: PyObjectId = Field(..., description="MongoDB ObjectId of the owning user")
    survey_id: Optional[PyObjectId] = Field(default=None, description="Survey that produced this plan (optional)")

    template_plan_id: str = Field(..., min_length=1, description="Workout template id (workout_plan_id)")

    source: Optional[str] = Field(
        default=None,
        max_length=64,
        description="Optional source tag, e.g. seed/onboarding/settings_update",
    )

    status: PlanStatus = PlanStatus.active

    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

    current_week: Optional[int] = Field(default=None, ge=1)
    current_day: Optional[int] = Field(default=None, ge=1)
    next_workout_key: Optional[str] = Field(default=None, min_length=1)

    progress: PlanProgress = Field(default_factory=PlanProgress)

    overrides: PlanOverrides = Field(default_factory=PlanOverrides)
    swaps: List[PlanSwap] = Field(default_factory=list)

    schedule: Optional[List[Dict[str, Any]]] = None

    model_config = {"extra": "forbid"}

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

    @field_validator("survey_id")
    @classmethod
    def validate_survey_id(cls, value: Any) -> Any:
        """
        Ensure survey_id is a valid ObjectId string when bson is available.
        survey_id is optional.
        """
        if value is None:
            return None

        if ObjectId is not None and isinstance(value, str) and not ObjectId.is_valid(value):
            raise ValueError(f"Invalid survey_id ObjectId: {value}")
        return value

    @field_validator("end_date")
    @classmethod
    def validate_end_date(cls, value: Optional[datetime], info) -> Optional[datetime]:
        """
        If both start_date and end_date are provided, ensure end_date >= start_date.
        """
        if value is None:
            return None

        start_date = info.data.get("start_date")
        if start_date and value < start_date:
            raise ValueError("end_date cannot be earlier than start_date")
        return value


class UserPlanCreate(UserPlanBase):
    """
    Payload for creating a user plan instance.
    """
    pass


class UserPlanUpdate(BaseModel):
    """
    Payload for PATCH updates to a user plan instance.
    All fields are optional.

    Note:
    - For nested fields like progress/overrides, your collection layer should
        update using dot-notation to avoid overwriting entire objects unless intended.
    """
    status: Optional[PlanStatus] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

    current_week: Optional[int] = Field(default=None, ge=1)
    current_day: Optional[int] = Field(default=None, ge=1)
    next_workout_key: Optional[str] = Field(default=None, min_length=1)

    progress: Optional[PlanProgress] = None
    overrides: Optional[PlanOverrides] = None
    swaps: Optional[List[PlanSwap]] = None
    schedule: Optional[List[Dict[str, Any]]] = None

    source: Optional[str] = Field(default=None, max_length=64)

    model_config = {"extra": "forbid"}


class UserPlanInDB(UserPlanBase):
    """
    Representation of a user plan document as stored in MongoDB.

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


class UserPlanPublic(BaseModel):
    """
    Public-facing user plan model returned to the client.
    """
    id: str
    user_id: str
    survey_id: Optional[str] = None

    template_plan_id: str
    status: PlanStatus

    source: Optional[str] = None

    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

    current_week: Optional[int] = None
    current_day: Optional[int] = None
    next_workout_key: Optional[str] = None

    progress: PlanProgress
    overrides: PlanOverrides
    swaps: List[PlanSwap]
    schedule: Optional[List[Dict[str, Any]]] = None

    created_at: datetime
    updated_at: datetime

    model_config = {"extra": "forbid"}

    @classmethod
    def from_db(cls, plan: UserPlanInDB) -> "UserPlanPublic":
        """
        Convert DB model to public model, ensuring ids are strings.
        """
        return cls(
            id=str(plan.id),
            user_id=str(plan.user_id),
            survey_id=str(plan.survey_id) if plan.survey_id else None,
            template_plan_id=plan.template_plan_id,
            status=plan.status,
            start_date=plan.start_date,
            end_date=plan.end_date,
            current_week=plan.current_week,
            current_day=plan.current_day,
            next_workout_key=plan.next_workout_key,
            progress=plan.progress,
            overrides=plan.overrides,
            swaps=plan.swaps,
            schedule=plan.schedule,
            created_at=plan.created_at,
            updated_at=plan.updated_at,
        )
