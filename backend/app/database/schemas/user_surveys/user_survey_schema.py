# backend/app/database/schemas/user_surveys/user_survey_schema.py

"""
MongoDB JSON Schema validator for the `user_surveys` collection.

This enforces the document shape at the database level so bad writes
can't slip in even if API validation is bypassed.
"""
from __future__ import annotations
import os
from typing import Any, Dict
from dotenv import load_dotenv
from pymongo.errors import OperationFailure
from backend.app.database.client import get_db

load_dotenv()

USERS_SURVEY_COLLECTION = os.getenv("MONGODB_USERS_SURVEY_COLLECTION", "user_surveys")
if not USERS_SURVEY_COLLECTION:
    raise RuntimeError("MONGODB_USERS_SURVEY_COLLECTION is not set in environment variables.")


USER_SURVEY_VALIDATOR: Dict[str, Any] = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": [
            "user_id",
            "name",
            "experience_level",
            "goal",
            "workout_duration_minutes",
            "include_cardio",
            "workout_days_per_week",
            "version",
            "created_at",
            "updated_at",
        ],
        "additionalProperties": False,
        "properties": {
            "_id": {"bsonType": "objectId"},
            "user_id": {"bsonType": "objectId", "description": "Owning user _id"},
            "name": {"bsonType": "string", "minLength": 1, "maxLength": 120},
            "experience_level": {
                "bsonType": "string",
                "enum": ["Beginner", "Intermediate", "Advanced"],
            },
            "goal": {
                "bsonType": "string",
                "enum": ["Build muscle", "Tone muscle", "Lose weight"],
            },
            "workout_duration_minutes": {
                "bsonType": "int",
                "enum": [30, 60, 90, 120],
                "description": "Workout duration stored as minutes",
            },
            "include_cardio": {"bsonType": "bool"},
            "workout_days_per_week": {"bsonType": "int", "minimum": 2, "maximum": 6},
            "version": {"bsonType": "int", "minimum": 1},
            "source": {"bsonType": ["string", "null"], "maxLength": 64},
            "created_at": {"bsonType": "date"},
            "updated_at": {"bsonType": "date"},
        },
    }
}


async def apply_user_survey_schema_validation(
    validation_level: str = "moderate",
    validation_action: str = "error",
) -> None:
    """
    Apply the schema validator to the user_surveys collection.

    If the collection doesn't exist yet, it will be created with the validator applied.
    """
    database = get_db()

    try:
        await database.command(
            {
                "collMod": USERS_SURVEY_COLLECTION,
                "validator": USER_SURVEY_VALIDATOR,
                "validationLevel": validation_level,
                "validationAction": validation_action,
            }
        )
    except OperationFailure as operation_failure:
        message = str(operation_failure)
        if "NamespaceNotFound" in message or "ns not found" in message:
            await database.create_collection(
                USERS_SURVEY_COLLECTION,
                validator=USER_SURVEY_VALIDATOR,
                validationLevel=validation_level,
                validationAction=validation_action,
            )
        else:
            raise