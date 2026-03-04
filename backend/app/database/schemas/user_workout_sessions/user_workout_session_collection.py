# backend/app/database/schemas/user_workout_sessions/user_workout_session_collection.py
"""
user_workout_session_collection.py

Async MongoDB (Motor) collection helpers for the `user_workout_sessions` collection.

This module provides:
- Index creation for common access patterns
- CRUD functions for workout session history

Notes:
- Uses Motor via `backend.app.database.client.get_db()`
- Uses ObjectId conversion helper from users_collection for consistency
- References exercises by `exercise_id` (string key), matching `exercises.exercise_id`
"""
from __future__ import annotations
import os
from typing import Any, Dict, List, Optional
from dotenv import load_dotenv
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from backend.app.database.client import get_db
from backend.app.database.schemas.users.users_collection import convert_to_object_id
from backend.app.database.schemas.users.user_model import now_utc

from .user_workout_session_model import (
    UserWorkoutSessionCreate,
    UserWorkoutSessionUpdate,
    UserWorkoutSessionInDB,
)

load_dotenv(dotenv_path="backend/.env")

USER_WORKOUTS_COLLECTION = os.getenv("MONGODB_USER_WORKOUTS_COLLECTION", "user_workout_sessions")
if not USER_WORKOUTS_COLLECTION:
    raise RuntimeError("MONGODB_USER_WORKOUTS_COLLECTION is not set in environment variables.")

EXERCISES_COLLECTION = os.getenv("MONGODB_EXERCISE_COLLECTION", "exercises")


def get_user_workout_sessions_collection():
    """
    Get a reference to the MongoDB user_workout_sessions collection.
    """
    database = get_db()
    return database[USER_WORKOUTS_COLLECTION]


def get_exercises_collection():
    """
    Get a reference to the MongoDB exercises collection.
    Used for validating `exercise_id` references on insert/update.
    """
    database = get_db()
    return database[EXERCISES_COLLECTION]


async def ensure_user_workout_session_indexes() -> None:
    """
    Create indexes for the user_workout_sessions collection.

    Index strategy:
    - compound: (user_id, date desc) for timeline/history views
    - optional: plan_instance_id for plan-scoped history queries
    """
    sessions = get_user_workout_sessions_collection()

    await sessions.create_index([("user_id", 1), ("date", -1)])
    await sessions.create_index("plan_instance_id")


async def _validate_exercise_ids_exist(exercise_ids: List[str]) -> None:
    """
    Validate that all provided exercise_ids exist in the exercises collection.

    This is a defensive check to prevent storing sessions with broken references.

    Raises:
        ValueError: if any exercise_id does not exist.
    """
    if not exercise_ids:
        return

    unique_ids = sorted({eid for eid in exercise_ids if eid})

    exercises = get_exercises_collection()
    cursor = exercises.find({"exercise_id": {"$in": unique_ids}}, {"exercise_id": 1})
    found: set[str] = set()
    async for doc in cursor:
        if "exercise_id" in doc:
            found.add(doc["exercise_id"])

    missing = [eid for eid in unique_ids if eid not in found]
    if missing:
        raise ValueError(f"Unknown exercise_id(s): {missing}")


async def create_user_workout_session(session: UserWorkoutSessionCreate) -> UserWorkoutSessionInDB:
    """
    Insert a new workout session document and return it as UserWorkoutSessionInDB.

    Important:
    - Converts user_id/plan_instance_id strings into ObjectIds for storage.
    - Sets created_at/updated_at.
    - Validates that referenced exercise_ids exist.
    """
    sessions = get_user_workout_sessions_collection()
    session_document = session.model_dump()

    current_time = now_utc()
    session_document["created_at"] = current_time
    session_document["updated_at"] = current_time

    user_object_id = convert_to_object_id(str(session_document["user_id"]))
    session_document["user_id"] = user_object_id

    if session_document.get("plan_instance_id") is not None:
        session_document["plan_instance_id"] = convert_to_object_id(str(session_document["plan_instance_id"]))

    # Validate exercise references
    exercise_ids = [ex.get("exercise_id") for ex in (session_document.get("exercises") or []) if isinstance(ex, dict)]
    await _validate_exercise_ids_exist(exercise_ids)

    try:
        insert_result = await sessions.insert_one(session_document)
    except DuplicateKeyError as error:
        raise ValueError("Duplicate key while inserting workout session.") from error

    created_doc = await sessions.find_one({"_id": insert_result.inserted_id})
    if not created_doc:
        raise RuntimeError("Failed to read workout session after insert.")

    return UserWorkoutSessionInDB(**created_doc)


async def get_user_workout_session_by_id(session_id: str) -> Optional[UserWorkoutSessionInDB]:
    """
    Fetch a workout session by MongoDB _id (string).
    """
    sessions = get_user_workout_sessions_collection()
    object_id = convert_to_object_id(session_id)

    doc = await sessions.find_one({"_id": object_id})
    return UserWorkoutSessionInDB(**doc) if doc else None


async def list_user_workout_sessions_for_user(user_id: str, limit: int = 50) -> List[UserWorkoutSessionInDB]:
    """
    List workout sessions for a user, newest first.
    """
    sessions = get_user_workout_sessions_collection()
    user_object_id = convert_to_object_id(user_id)

    cursor = sessions.find({"user_id": user_object_id}).sort("date", -1).limit(limit)
    results: List[UserWorkoutSessionInDB] = []
    async for doc in cursor:
        results.append(UserWorkoutSessionInDB(**doc))
    return results


async def list_user_workout_sessions_for_plan(plan_instance_id: str, limit: int = 50) -> List[UserWorkoutSessionInDB]:
    """
    List workout sessions for a specific plan instance, newest first.
    """
    sessions = get_user_workout_sessions_collection()
    plan_object_id = convert_to_object_id(plan_instance_id)

    cursor = sessions.find({"plan_instance_id": plan_object_id}).sort("date", -1).limit(limit)
    results: List[UserWorkoutSessionInDB] = []
    async for doc in cursor:
        results.append(UserWorkoutSessionInDB(**doc))
    return results


async def update_user_workout_session(session_id: str, patch: UserWorkoutSessionUpdate) -> Optional[UserWorkoutSessionInDB]:
    """
    Patch a workout session by id. Only updates provided fields.
    Updates updated_at automatically.

    Notes:
    - `exercises` and `totals` are treated as full replacements if provided.
        (This keeps the logic simple and avoids complex partial nested updates.)
    - Validates exercise_ids if exercises are replaced.
    """
    sessions = get_user_workout_sessions_collection()
    object_id = convert_to_object_id(session_id)

    patch_payload = patch.model_dump(exclude_none=True)
    if not patch_payload:
        existing = await sessions.find_one({"_id": object_id})
        return UserWorkoutSessionInDB(**existing) if existing else None

    update_fields: Dict[str, Any] = dict(patch_payload)
    update_fields["updated_at"] = now_utc()

    if "exercises" in patch_payload and isinstance(patch_payload["exercises"], list):
        exercise_ids = [
            ex.get("exercise_id") for ex in patch_payload["exercises"]
            if isinstance(ex, dict) and ex.get("exercise_id")
        ]
        await _validate_exercise_ids_exist(exercise_ids)

    updated_doc = await sessions.find_one_and_update(
        {"_id": object_id},
        {"$set": update_fields},
        return_document=ReturnDocument.AFTER,
    )

    return UserWorkoutSessionInDB(**updated_doc) if updated_doc else None


async def delete_user_workout_session(session_id: str) -> bool:
    """
    Hard delete a workout session document.
    """
    sessions = get_user_workout_sessions_collection()
    object_id = convert_to_object_id(session_id)

    delete_result = await sessions.delete_one({"_id": object_id})
    return delete_result.deleted_count == 1
