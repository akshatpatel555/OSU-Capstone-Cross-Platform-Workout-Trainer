# backend/app/database/schemas/user_plans/user_plan_collection.py

"""
user_plan_collection.py

Async MongoDB (Motor) collection helpers for the `user_plans` collection.

This module provides:
- Index creation for common access patterns
- CRUD functions for user plan instances
- Helper queries like "active plan for a user"

Notes:
- Uses Motor via `backend.app.database.client.get_db()`
- Uses ObjectId conversion helper from users_collection for consistency
- Uses Pydantic models from user_plan_model for validation/typing
"""
from __future__ import annotations
import os
from dotenv import load_dotenv
from typing import Any, Dict, List, Optional
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from backend.app.database.client import get_db
from backend.app.database.schemas.users.users_collection import convert_to_object_id
from backend.app.database.schemas.users.user_model import now_utc

from .user_plan_model import (
    UserPlanCreate,
    UserPlanUpdate,
    UserPlanInDB,
    PlanStatus,
)

load_dotenv(dotenv_path="backend/.env")

USER_PLANS_COLLECTION = os.getenv("MONGODB_USER_PLANS_COLLECTION", "user_plans")
if not USER_PLANS_COLLECTION:
    raise RuntimeError("MONGODB_USER_PLANS_COLLECTION is not set in environment variables.")


def get_user_plans_collection():
    """
    Get a reference to the MongoDB user_plans collection.
    """
    database = get_db()
    return database[USER_PLANS_COLLECTION]


def remove_none_values(values: Dict[str, Any]) -> Dict[str, Any]:
    """
    Remove keys with None values (useful for PATCH updates).
    """
    return {key: value for key, value in values.items() if value is not None}


async def ensure_user_plan_indexes() -> None:
    """
    Create indexes for the user_plans collection.

    Index strategy:
    - user_id (fast lookup of a user's plans)
    - (user_id, status) (fast lookup of active plan, or filtering)
    """
    plans = get_user_plans_collection()

    await plans.create_index("user_id")
    await plans.create_index([("user_id", 1), ("status", 1)])


async def create_user_plan(plan: UserPlanCreate) -> UserPlanInDB:
    """
    Insert a new user plan document and return it as UserPlanInDB.

    Important:
    - Converts user_id/survey_id strings into ObjectIds for storage.
    - Sets created_at/updated_at.
    """
    plans = get_user_plans_collection()
    plan_document = plan.model_dump()

    current_time = now_utc()
    plan_document["created_at"] = current_time
    plan_document["updated_at"] = current_time

    user_object_id = convert_to_object_id(str(plan_document["user_id"]))
    plan_document["user_id"] = user_object_id

    if plan_document.get("survey_id") is not None:
        plan_document["survey_id"] = convert_to_object_id(str(plan_document["survey_id"]))

    try:
        insert_result = await plans.insert_one(plan_document)
    except DuplicateKeyError as error:
        raise ValueError("Duplicate key while inserting user plan.") from error

    created_plan = await plans.find_one({"_id": insert_result.inserted_id})
    if not created_plan:
        raise RuntimeError("Failed to read user plan after insert.")

    return UserPlanInDB(**created_plan)


async def get_user_plan_by_id(plan_id: str) -> Optional[UserPlanInDB]:
    """
    Fetch a user plan by MongoDB _id (string).
    """
    plans = get_user_plans_collection()
    object_id = convert_to_object_id(plan_id)

    doc = await plans.find_one({"_id": object_id})
    return UserPlanInDB(**doc) if doc else None


async def list_user_plans_for_user(user_id: str, limit: int = 50) -> List[UserPlanInDB]:
    """
    List plan instances for a user, newest first.
    """
    plans = get_user_plans_collection()
    user_object_id = convert_to_object_id(user_id)

    cursor = plans.find({"user_id": user_object_id}).sort("created_at", -1).limit(limit)
    results: List[UserPlanInDB] = []
    async for doc in cursor:
        results.append(UserPlanInDB(**doc))
    return results


async def get_active_user_plan_for_user(user_id: str) -> Optional[UserPlanInDB]:
    """
    Fetch the active plan instance for a user (if any).
    """
    plans = get_user_plans_collection()
    user_object_id = convert_to_object_id(user_id)

    doc = await plans.find_one({"user_id": user_object_id, "status": PlanStatus.active})
    return UserPlanInDB(**doc) if doc else None


async def update_user_plan(plan_id: str, patch: UserPlanUpdate) -> Optional[UserPlanInDB]:
    """
    Patch a plan by id. Only updates provided fields.
    Updates updated_at automatically.

    Notes on nested fields:
    - For `progress` and `overrides`, we flatten dict updates into dot-notation
        to avoid overwriting the whole object unless desired.
    - `swaps` and `schedule` are treated as full replacements if provided.
    """
    plans = get_user_plans_collection()
    object_id = convert_to_object_id(plan_id)

    patch_payload = patch.model_dump(exclude_none=True)

    if not patch_payload:
        existing = await plans.find_one({"_id": object_id})
        return UserPlanInDB(**existing) if existing else None

    update_fields: Dict[str, Any] = {}

    for top_level_field in (
        "status",
        "start_date",
        "end_date",
        "current_week",
        "current_day",
        "next_workout_key",
    ):
        if top_level_field in patch_payload:
            update_fields[top_level_field] = patch_payload[top_level_field]

    if "progress" in patch_payload and isinstance(patch_payload["progress"], dict):
        for key, value in patch_payload["progress"].items():
            update_fields[f"progress.{key}"] = value

    if "overrides" in patch_payload and isinstance(patch_payload["overrides"], dict):
        overrides_data = patch_payload["overrides"].get("data")
        if isinstance(overrides_data, dict):
            for key, value in overrides_data.items():
                update_fields[f"overrides.data.{key}"] = value
        else:
            update_fields["overrides"] = patch_payload["overrides"]

    if "swaps" in patch_payload:
        update_fields["swaps"] = patch_payload["swaps"]

    if "schedule" in patch_payload:
        update_fields["schedule"] = patch_payload["schedule"]

    if not update_fields:
        existing = await plans.find_one({"_id": object_id})
        return UserPlanInDB(**existing) if existing else None

    update_fields["updated_at"] = now_utc()

    updated_doc = await plans.find_one_and_update(
        {"_id": object_id},
        {"$set": update_fields},
        return_document=ReturnDocument.AFTER,
    )

    return UserPlanInDB(**updated_doc) if updated_doc else None


async def delete_user_plan(plan_id: str) -> bool:
    """
    Hard delete a user plan document.
    """
    plans = get_user_plans_collection()
    object_id = convert_to_object_id(plan_id)

    delete_result = await plans.delete_one({"_id": object_id})
    return delete_result.deleted_count == 1
