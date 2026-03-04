# backend/app/database/schemas/user_workout_sessions/user_workout_session_model.py
"""
user_workout_session_model.py

Pydantic models for the `user_workout_sessions` MongoDB collection.

One document per completed workout session ("what they actually did").

Design goals:
- Store ownership via Mongo ObjectId references (user_id, optional plan_instance_id).
- Reference exercises by stable string key `exercise_id` (matches exercises.exercise_id).
- Keep nested performed data (sets) in the session document for accurate history.
- Keep API payloads JSON-friendly (ObjectIds represented as strings).
"""
from __future__ import annotations
from datetime import datetime
from typing import Any, List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator
from backend.app.database.schemas.users.user_model import PyObjectId, now_utc

try:
    from bson import ObjectId
except Exception:
    ObjectId = None


class PerformedSet(BaseModel):
    """
    A single set performed for an exercise during the session.
    """
    reps: int = Field(..., ge=0, description="Repetitions performed")
    weight: float = Field(..., ge=0, description="Weight used (units based on user preferences)")

    rpe: Optional[float] = Field(default=None, ge=0, le=10, description="Rate of perceived exertion (0-10)")
    rir: Optional[int] = Field(default=None, ge=0, le=10, description="Reps in reserve (0-10)")

    completed: bool = Field(default=True, description="Whether the set was completed as intended")

    model_config = {"extra": "forbid"}


class PerformedExercise(BaseModel):
    """
    An exercise performed during the session.
    """
    exercise_id: str = Field(..., min_length=1, description="References exercises.exercise_id")
    sets: List[PerformedSet] = Field(default_factory=list)

    notes: Optional[str] = Field(default=None, max_length=2000)

    model_config = {"extra": "forbid"}


class SessionTotals(BaseModel):
    """
    Optional precomputed totals for the session.

    Keep this optional so you can add it later without breaking existing docs.
    """
    total_sets: Optional[int] = Field(default=None, ge=0)
    total_reps: Optional[int] = Field(default=None, ge=0)
    total_volume: Optional[float] = Field(
        default=None,
        ge=0,
        description="Example volume metric: sum(weight * reps) across completed sets",
    )

    model_config = {"extra": "forbid"}


class UserWorkoutSessionBase(BaseModel):
    """
    Shared fields for a workout session document.
    """
    user_id: PyObjectId = Field(..., description="MongoDB ObjectId of the owning user")
    plan_instance_id: Optional[PyObjectId] = Field(
        default=None,
        description="Optional reference to user_plans._id",
    )

    # Store as a datetime in Mongo
    date: datetime = Field(..., description="Workout completion timestamp")

    workout_key: Optional[str] = Field(
        default=None,
        min_length=1,
        description='Stable key/identifier (e.g., "pull_a" / "day_1")',
    )
    workout_label: Optional[str] = Field(
        default=None,
        min_length=1,
        description='User-friendly label (e.g., "Pull A")',
    )

    duration_minutes: Optional[int] = Field(default=None, ge=0)
    notes: Optional[str] = Field(default=None, max_length=5000)

    exercises: List[PerformedExercise] = Field(default_factory=list)

    totals: Optional[SessionTotals] = None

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

    @field_validator("plan_instance_id")
    @classmethod
    def validate_plan_instance_id(cls, value: Any) -> Any:
        """
        Ensure plan_instance_id is a valid ObjectId string when bson is available.
        plan_instance_id is optional.
        """
        if value is None:
            return None

        if ObjectId is not None and isinstance(value, str) and not ObjectId.is_valid(value):
            raise ValueError(f"Invalid plan_instance_id ObjectId: {value}")
        return value

    @model_validator(mode="after")
    def ensure_workout_identity(self) -> "UserWorkoutSessionBase":
        """
        Require at least one of workout_key or workout_label so the session can be identified.
        """
        if not self.workout_key and not self.workout_label:
            raise ValueError("At least one of workout_key or workout_label must be provided")
        return self


class UserWorkoutSessionCreate(UserWorkoutSessionBase):
    """
    Payload for creating a workout session.
    """
    pass


class UserWorkoutSessionUpdate(BaseModel):
    """
    Payload for patching a workout session (optional support).
    Everything is optional for PATCH partial updates.
    """
    date: Optional[datetime] = None

    workout_key: Optional[str] = Field(default=None, min_length=1)
    workout_label: Optional[str] = Field(default=None, min_length=1)

    duration_minutes: Optional[int] = Field(default=None, ge=0)
    notes: Optional[str] = Field(default=None, max_length=5000)

    exercises: Optional[List[PerformedExercise]] = None
    totals: Optional[SessionTotals] = None

    model_config = {"extra": "forbid"}

    @model_validator(mode="after")
    def ensure_some_change(self) -> "UserWorkoutSessionUpdate":
        """
        Helpful guard so empty PATCH payloads don't silently no-op.
        """
        if not self.model_dump(exclude_none=True):
            raise ValueError("At least one field must be provided for update")
        return self


class UserWorkoutSessionInDB(UserWorkoutSessionBase):
    """
    Representation of a workout session document as stored in MongoDB.

    `_id` is stored as ObjectId in Mongo, but represented as a string in the API.
    """
    id: PyObjectId = Field(alias="_id")

    created_at: datetime = Field(default_factory=now_utc)
    updated_at: datetime = Field(default_factory=now_utc)

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "extra": "forbid",
        "json_encoders": {datetime: lambda dt: dt.isoformat()},
    }


class UserWorkoutSessionPublic(BaseModel):
    """
    Public-facing workout session model returned to the client.
    """
    id: str
    user_id: str
    plan_instance_id: Optional[str] = None

    date: datetime

    workout_key: Optional[str] = None
    workout_label: Optional[str] = None

    duration_minutes: Optional[int] = None
    notes: Optional[str] = None

    exercises: List[PerformedExercise]
    totals: Optional[SessionTotals] = None

    created_at: datetime
    updated_at: datetime

    model_config = {"extra": "forbid"}

    @classmethod
    def from_db(cls, session: UserWorkoutSessionInDB) -> "UserWorkoutSessionPublic":
        """
        Convert DB model to public model, ensuring ids are strings.
        """
        return cls(
            id=str(session.id),
            user_id=str(session.user_id),
            plan_instance_id=str(session.plan_instance_id) if session.plan_instance_id else None,
            date=session.date,
            workout_key=session.workout_key,
            workout_label=session.workout_label,
            duration_minutes=session.duration_minutes,
            notes=session.notes,
            exercises=session.exercises,
            totals=session.totals,
            created_at=session.created_at,
            updated_at=session.updated_at,
        )
