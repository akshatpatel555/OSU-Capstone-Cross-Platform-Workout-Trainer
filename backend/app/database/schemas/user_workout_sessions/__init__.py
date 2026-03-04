# backend/app/database/schemas/user_workout_sessions/__init__.py
"""
User workout sessions schema package.

Exports:
- Pydantic models for the `user_workout_sessions` collection
- Async collection helpers (indexes + CRUD)
- MongoDB JSON Schema validation apply function
"""

# Models
from .user_workout_session_model import (
    PerformedSet,
    PerformedExercise,
    SessionTotals,
    UserWorkoutSessionBase,
    UserWorkoutSessionCreate,
    UserWorkoutSessionUpdate,
    UserWorkoutSessionInDB,
    UserWorkoutSessionPublic,
)

# Collection helpers
from .user_workout_session_collection import (
    ensure_user_workout_session_indexes,
    create_user_workout_session,
    get_user_workout_session_by_id,
    list_user_workout_sessions_for_user,
    list_user_workout_sessions_for_plan,
    update_user_workout_session,
    delete_user_workout_session,
)

# Schema validation
from .user_workout_session_schema import apply_user_workout_session_schema_validation

__all__ = [
    # Models
    "PerformedSet",
    "PerformedExercise",
    "SessionTotals",
    "UserWorkoutSessionBase",
    "UserWorkoutSessionCreate",
    "UserWorkoutSessionUpdate",
    "UserWorkoutSessionInDB",
    "UserWorkoutSessionPublic",
    # Collection helpers
    "ensure_user_workout_session_indexes",
    "create_user_workout_session",
    "get_user_workout_session_by_id",
    "list_user_workout_sessions_for_user",
    "list_user_workout_sessions_for_plan",
    "update_user_workout_session",
    "delete_user_workout_session",
    # Schema validation
    "apply_user_workout_session_schema_validation",
]
