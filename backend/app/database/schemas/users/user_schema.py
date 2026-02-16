# backend/app/database/schemas/users/user_schema.py

"""
MongoDB JSON Schema validator for the `users` collection.

This enforces the document shape at the database level so bad writes
can't slip in even if API validation is bypassed.
"""

from __future__ import annotations
import os
from dotenv import load_dotenv
from typing import Any, Dict
from pymongo.errors import OperationFailure
from backend.app.database.client import get_db

load_dotenv()

USERS_COLLECTION_NAME = os.getenv("MONGODB_USERS_COLLECTION", "users")
if not USERS_COLLECTION_NAME:
    raise RuntimeError("MONGODB_USERS_COLLECTION is not set in environment variables.")


USER_VALIDATOR: Dict[str, Any] = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["email", "auth", "profile", "preferences", "status", "roles", "created_at", "updated_at"],
        "additionalProperties": False,
        "properties": {
            "_id": {"bsonType": "objectId"},
            "email": {"bsonType": "string", "description": "User email (store lowercase)"},
            "display_name": {"bsonType": ["string", "null"]},
            "avatar_url": {"bsonType": ["string", "null"]},
            "auth": {
                "bsonType": "object",
                "required": ["provider"],
                "additionalProperties": False,
                "properties": {
                    "provider": {
                        "bsonType": "string",
                        "enum": ["email", "google", "apple"],
                    },
                    "provider_user_id": {"bsonType": ["string", "null"]},
                },
            },
            "profile": {
                "bsonType": "object",
                "required": ["units", "timezone"],
                "additionalProperties": False,
                "properties": {
                    "age": {"bsonType": ["int", "null"], "minimum": 0, "maximum": 120},
                    "sex": {"bsonType": ["string", "null"]},
                    "height_cm": {"bsonType": ["double", "int", "null"], "minimum": 0},
                    "weight_kg": {"bsonType": ["double", "int", "null"], "minimum": 0},
                    "units": {"bsonType": "string", "enum": ["imperial", "metric"]},
                    "timezone": {"bsonType": "string"},
                },
            },
            "preferences": {
                "bsonType": "object",
                "required": [],
                "additionalProperties": False,
                "properties": {
                    "weekly_workout_days_default": {"bsonType": ["int", "null"], "minimum": 1, "maximum": 7},
                    "include_cardio_default": {"bsonType": ["bool", "null"]},
                    "experience_level_default": {
                        "bsonType": ["string", "null"],
                        "enum": ["Beginner", "Intermediate", "Advanced", None],
                    },
                },
            },
            "status": {"bsonType": "string", "enum": ["active", "disabled", "deleted"]},
            "roles": {
                "bsonType": "array",
                "items": {"bsonType": "string"},
            },
            "latest_survey_id": {"bsonType": ["objectId", "null"]},
            "active_plan_id": {"bsonType": ["objectId", "null"]},
            "created_at": {"bsonType": "date"},
            "updated_at": {"bsonType": "date"},
            "last_login_at": {"bsonType": ["date", "null"]},
        },
    }
}


async def apply_user_schema_validation(
    validation_level: str = "moderate",
    validation_action: str = "error",
) -> None:
    """
    Apply the schema validator to the users collection.
    """
    database = get_db()

    try:
        await database.command(
            {
                "collMod": USERS_COLLECTION_NAME,
                "validator": USER_VALIDATOR,
                "validationLevel": validation_level,
                "validationAction": validation_action,
            }
        )
    except OperationFailure as operation_failure:
        message = str(operation_failure)
        if "NamespaceNotFound" in message or "ns not found" in message:
            await database.create_collection(
                USERS_COLLECTION_NAME,
                validator=USER_VALIDATOR,
                validationLevel=validation_level,
                validationAction=validation_action,
            )
        else:
            raise
