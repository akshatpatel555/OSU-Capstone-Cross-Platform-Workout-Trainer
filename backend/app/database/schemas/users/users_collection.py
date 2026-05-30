# backend/app/database/schemas/users/users_collection.py

from __future__ import annotations
import os
from dotenv import load_dotenv
from typing import Any, Dict, Optional
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from backend.app.database.client import get_db
from .user_model import UserCreate, UserUpdate, UserInDB, now_utc


load_dotenv(dotenv_path="backend/.env")

try:
    from bson import ObjectId
except Exception:
    ObjectId = None

USERS_COLLECTION_NAME = os.getenv("MONGODB_USERS_COLLECTION")
if not USERS_COLLECTION_NAME:
    raise RuntimeError("MONGODB_USERS_COLLECTION is not set in environment variables.")

def get_users_collection():
    """
    Get a reference to the MongoDB users collection.
    """
    database = get_db()
    return database[USERS_COLLECTION_NAME]

def convert_to_object_id(id_string: str) -> "ObjectId":
    """
    Convert a string id to a Mongo ObjectId, with validation.
    """
    if ObjectId is None:
        raise RuntimeError("bson.ObjectId is not available. Ensure pymongo/bson is installed.")
    if not ObjectId.is_valid(id_string):
        raise ValueError(f"Invalid ObjectId: {id_string}")
    return ObjectId(id_string)

def remove_none_values(values: Dict[str, Any]) -> Dict[str, Any]:
    """
    Remove keys with None values (useful for PATCH updates).
    """
    return {key: value for key, value in values.items() if value is not None}

async def ensure_user_indexes() -> None:
    """
    Create indexes for the users collection.
    """
    users_collection = get_users_collection()

    # Unique email (most important)
    await users_collection.create_index("email", unique=True)

    # Enforce uniqueness for OAuth provider IDs when present.
    await users_collection.create_index(
        [("auth.provider", 1), ("auth.provider_user_id", 1)],
        unique=True,
        partialFilterExpression={"auth.provider_user_id": {"$type": "string"}},
    )

async def create_user(user: UserCreate) -> UserInDB:
    """
    Insert a new user document and return it as UserInDB.
    """
    users_collection = get_users_collection()

    user_document = user.model_dump()

    current_time = now_utc()
    user_document["created_at"] = current_time
    user_document["updated_at"] = current_time
    # added in for tests
    user_document["latest_survey_id"] = None
    user_document["active_plan_id"] = None
    user_document["last_login_at"] = None

    try:
        insert_result = await users_collection.insert_one(user_document)
    except DuplicateKeyError as error:
        raise ValueError("User already exists (duplicate key).") from error

    created_user_document = await users_collection.find_one({"_id": insert_result.inserted_id})
    if not created_user_document:
        raise RuntimeError("Failed to read user after insert.")

    return UserInDB(**created_user_document)

async def get_user_by_id(user_id: str) -> Optional[UserInDB]:
    """
    Fetch a user by MongoDB _id (string).
    """
    users_collection = get_users_collection()
    object_id = convert_to_object_id(user_id)

    user_document = await users_collection.find_one({"_id": object_id})
    return UserInDB(**user_document) if user_document else None


async def get_user_by_email(email: str) -> Optional[UserInDB]:
    """
    Fetch a user by email (case-insensitive).
    """
    users_collection = get_users_collection()
    normalized_email = email.lower()

    user_document = await users_collection.find_one({"email": normalized_email})
    return UserInDB(**user_document) if user_document else None

async def update_user(user_id: str, patch: UserUpdate) -> Optional[UserInDB]:
    """
    Patch a user by id. Only updates provided fields.
    Updates updated_at automatically.
    """
    users_collection = get_users_collection()
    object_id = convert_to_object_id(user_id)

    patch_payload = patch.model_dump(exclude_none=True)

    update_fields: Dict[str, Any] = {}

    # for top_level_field in ("display_name", "avatar_url", "status", "roles"):
    #     if top_level_field in patch_payload:
    #         update_fields[top_level_field] = patch_payload[top_level_field]


    for top_level_field in (
        "display_name",
        "avatar_url",
        "status",
        "roles",
        "latest_survey_id",
        "active_plan_id",
    ):
        if top_level_field in patch_payload:
            value = patch_payload[top_level_field]

            # Store these pointers as real ObjectIds when provided as strings
            if top_level_field in ("latest_survey_id", "active_plan_id") and value is not None:
                value = convert_to_object_id(str(value))

            update_fields[top_level_field] = value


    if "profile" in patch_payload and isinstance(patch_payload["profile"], dict):
        for key, value in patch_payload["profile"].items():
            update_fields[f"profile.{key}"] = value

    if "preferences" in patch_payload and isinstance(patch_payload["preferences"], dict):
        for key, value in patch_payload["preferences"].items():
            update_fields[f"preferences.{key}"] = value

    if not update_fields:
        existing_user_document = await users_collection.find_one({"_id": object_id})
        return UserInDB(**existing_user_document) if existing_user_document else None

    update_fields["updated_at"] = now_utc()

    updated_user_document = await users_collection.find_one_and_update(
        {"_id": object_id},
        {"$set": update_fields},
        return_document=ReturnDocument.AFTER,
    )

    return UserInDB(**updated_user_document) if updated_user_document else None

async def set_last_login(user_id: str) -> bool:
    """
    Update last_login_at and updated_at for a user.
    """
    users_collection = get_users_collection()
    object_id = convert_to_object_id(user_id)

    current_time = now_utc()
    update_result = await users_collection.update_one(
        {"_id": object_id},
        {"$set": {"last_login_at": current_time, "updated_at": current_time}},
    )
    return update_result.matched_count == 1


async def soft_delete_user(user_id: str) -> bool:
    """
    Soft delete: mark status='deleted' instead of removing the document.
    """
    users_collection = get_users_collection()
    object_id = convert_to_object_id(user_id)

    update_result = await users_collection.update_one(
        {"_id": object_id},
        {"$set": {"status": "deleted", "updated_at": now_utc()}},
    )
    return update_result.matched_count == 1


async def hard_delete_user(user_id: str) -> bool:
    """
    Hard delete: actually removes the document.
    """
    users_collection = get_users_collection()
    object_id = convert_to_object_id(user_id)

    delete_result = await users_collection.delete_one({"_id": object_id})
    return delete_result.deleted_count == 1
