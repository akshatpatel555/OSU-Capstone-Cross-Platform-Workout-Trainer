# backend/app/database/schemas/user_surveys/user_surveys_collection.py
from __future__ import annotations
import os
from dotenv import load_dotenv
from typing import Any, Dict, List, Optional
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from backend.app.database.client import get_db
from backend.app.database.schemas.users.users_collection import convert_to_object_id
from backend.app.database.schemas.users.user_model import now_utc

from .user_survey_model import (
    UserSurveyCreate,
    UserSurveyUpdate,
    UserSurveyInDB,
)

load_dotenv(dotenv_path="backend/.env")

USERS_SURVEY_COLLECTION = os.getenv("MONGODB_USERS_SURVEY_COLLECTION", "user_surveys")
USERS_COLLECTION = os.getenv("MONGODB_USERS_COLLECTION", "users")


def get_user_surveys_collection():
    """
    Get a reference to the MongoDB user_surveys collection.
    """
    database = get_db()
    return database[USERS_SURVEY_COLLECTION]


def get_users_collection():
    """
    Get a reference to the MongoDB users collection.
    """
    database = get_db()
    return database[USERS_COLLECTION]


def remove_none_values(values: Dict[str, Any]) -> Dict[str, Any]:
    """
    Remove keys with None values (useful for PATCH updates).
    """
    return {key: value for key, value in values.items() if value is not None}


async def ensure_user_survey_indexes() -> None:
    """
    Create indexes for the user_surveys collection.

    Index strategy:
    - user_id (fast lookup of a user's survey history)
    - (user_id, created_at desc) (fast "latest survey" retrieval)
    """
    surveys = get_user_surveys_collection()

    await surveys.create_index("user_id")
    await surveys.create_index([("user_id", 1), ("created_at", -1)])


async def create_user_survey(survey: UserSurveyCreate) -> UserSurveyInDB:
    """
    Insert a new user survey document, update the owning user's latest_survey_id,
    and return the inserted survey as UserSurveyInDB.

    This function performs two writes:
    1) Insert into user_surveys
    2) Update users.latest_survey_id to point to this new survey
    """
    surveys = get_user_surveys_collection()
    users = get_users_collection()

    survey_document = survey.model_dump()

    current_time = now_utc()
    survey_document["created_at"] = current_time
    survey_document["updated_at"] = current_time

    user_object_id = convert_to_object_id(str(survey_document["user_id"]))
    survey_document["user_id"] = user_object_id

    try:
        insert_result = await surveys.insert_one(survey_document)
    except DuplicateKeyError as error:
        raise ValueError("Duplicate key while inserting user survey.") from error

    created_survey = await surveys.find_one({"_id": insert_result.inserted_id})
    if not created_survey:
        raise RuntimeError("Failed to read user survey after insert.")

    updated_user = await users.find_one_and_update(
        {"_id": user_object_id},
        {"$set": {"latest_survey_id": insert_result.inserted_id, "updated_at": current_time}},
        return_document=ReturnDocument.AFTER,
    )
    if not updated_user:
        await surveys.delete_one({"_id": insert_result.inserted_id})
        raise ValueError(f"User not found for user_id={user_object_id}")

    return UserSurveyInDB(**created_survey)


async def get_user_survey_by_id(survey_id: str) -> Optional[UserSurveyInDB]:
    """
    Fetch a survey by MongoDB _id (string).
    """
    surveys = get_user_surveys_collection()
    object_id = convert_to_object_id(survey_id)

    doc = await surveys.find_one({"_id": object_id})
    return UserSurveyInDB(**doc) if doc else None


async def list_user_surveys_for_user(user_id: str, limit: int = 50) -> List[UserSurveyInDB]:
    """
    List survey submissions for a user, newest first.
    """
    surveys = get_user_surveys_collection()
    user_object_id = convert_to_object_id(user_id)

    cursor = surveys.find({"user_id": user_object_id}).sort("created_at", -1).limit(limit)
    results: List[UserSurveyInDB] = []
    async for doc in cursor:
        results.append(UserSurveyInDB(**doc))
    return results


async def get_latest_user_survey_for_user(user_id: str) -> Optional[UserSurveyInDB]:
    """
    Fetch the most recent survey submission for a user.
    """
    surveys = get_user_surveys_collection()
    user_object_id = convert_to_object_id(user_id)

    doc = await surveys.find_one({"user_id": user_object_id}, sort=[("created_at", -1)])
    return UserSurveyInDB(**doc) if doc else None


async def update_user_survey(survey_id: str, patch: UserSurveyUpdate) -> Optional[UserSurveyInDB]:
    """
    Patch a survey by id. Only updates provided fields.
    Updates updated_at automatically.

    Note: Most applications treat surveys as immutable history;
    this is provided for admin/debug use.
    """
    surveys = get_user_surveys_collection()
    object_id = convert_to_object_id(survey_id)

    patch_payload = patch.model_dump(exclude_none=True)

    if not patch_payload:
        existing = await surveys.find_one({"_id": object_id})
        return UserSurveyInDB(**existing) if existing else None

    update_fields: Dict[str, Any] = dict(patch_payload)
    update_fields["updated_at"] = now_utc()

    updated_doc = await surveys.find_one_and_update(
        {"_id": object_id},
        {"$set": update_fields},
        return_document=ReturnDocument.AFTER,
    )

    return UserSurveyInDB(**updated_doc) if updated_doc else None


async def delete_user_survey(survey_id: str) -> bool:
    """
    Hard delete a survey document.
    """
    surveys = get_user_surveys_collection()
    object_id = convert_to_object_id(survey_id)

    delete_result = await surveys.delete_one({"_id": object_id})
    return delete_result.deleted_count == 1