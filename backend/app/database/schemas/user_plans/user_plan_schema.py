# backend/app/database/schemas/user_plans/user_plan_schema.py

"""
user_plan_schema.py

MongoDB JSON Schema validator for the `user_plans` collection.

This enforces the document shape at the database level so bad writes
can't slip in even if API validation is bypassed.

Notes:
- We store ObjectId references for `user_id` and `survey_id` (when present).
- We store `template_plan_id` as a stable string key (workout_plan_id).
- We keep `overrides` flexible via `overrides.data` as an object (free-form).
- Arrays like `swaps` have a defined shape (from_exercise_id/to_exercise_id).
"""
from __future__ import annotations
import os
from typing import Any, Dict
from dotenv import load_dotenv
from pymongo.errors import OperationFailure
from backend.app.database.client import get_db

load_dotenv()

USER_PLANS_COLLECTION = os.getenv("MONGODB_USER_PLANS_COLLECTION", "user_plans")
if not USER_PLANS_COLLECTION:
    raise RuntimeError("MONGODB_USER_PLANS_COLLECTION is not set in environment variables.")


USER_PLAN_VALIDATOR: Dict[str, Any] = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": [
            "user_id",
            "template_plan_id",
            "status",
            "progress",
            "overrides",
            "swaps",
            "created_at",
            "updated_at",
        ],
        "additionalProperties": False,
        "properties": {
            "_id": {"bsonType": "objectId"},
            "user_id": {"bsonType": "objectId", "description": "Owning user _id"},
            "survey_id": {"bsonType": ["objectId", "null"], "description": "Survey _id that produced this plan"},
            "template_plan_id": {"bsonType": "string", "minLength": 1, "description": "Workout template workout_plan_id"},

            "source": {"bsonType": ["string", "null"], "maxLength": 64},

            "status": {"bsonType": "string", "enum": ["active", "paused", "completed", "abandoned"]},
            "start_date": {"bsonType": ["date", "null"]},
            "end_date": {"bsonType": ["date", "null"]},
            "current_week": {"bsonType": ["int", "null"], "minimum": 1},
            "current_day": {"bsonType": ["int", "null"], "minimum": 1},
            "next_workout_key": {"bsonType": ["string", "null"], "minLength": 1},
            "progress": {
                "bsonType": "object",
                "required": ["total_workouts_completed"],
                "additionalProperties": False,
                "properties": {
                    "total_workouts_completed": {"bsonType": "int", "minimum": 0},
                    "total_workouts_planned": {"bsonType": ["int", "null"], "minimum": 0},
                    "percent_complete": {"bsonType": ["double", "int", "null"], "minimum": 0, "maximum": 100},
                },
            },
            "overrides": {
                "bsonType": "object",
                "required": ["data"],
                "additionalProperties": False,
                "properties": {
                    "data": {"bsonType": "object"},
                },
            },
            "swaps": {
                "bsonType": "array",
                "items": {
                    "bsonType": "object",
                    "required": ["from_exercise_id", "to_exercise_id"],
                    "additionalProperties": False,
                    "properties": {
                        "from_exercise_id": {"bsonType": "string", "minLength": 1},
                        "to_exercise_id": {"bsonType": "string", "minLength": 1},
                    },
                },
            },
            "schedule": {
                "bsonType": ["array", "null"],
                "description": "Optional pre-generated schedule (free-form objects)",
                "items": {"bsonType": "object"},
            },
            "created_at": {"bsonType": "date"},
            "updated_at": {"bsonType": "date"},
        },
    }
}


async def apply_user_plan_schema_validation(
    validation_level: str = "moderate",
    validation_action: str = "error",
) -> None:
    """
    Apply the schema validator to the user_plans collection.
    If the collection doesn't exist yet, it will be created with the validator applied.
    """
    database = get_db()

    try:
        await database.command(
            {
                "collMod": USER_PLANS_COLLECTION,
                "validator": USER_PLAN_VALIDATOR,
                "validationLevel": validation_level,
                "validationAction": validation_action,
            }
        )
    except OperationFailure as operation_failure:
        message = str(operation_failure)
        if "NamespaceNotFound" in message or "ns not found" in message:
            await database.create_collection(
                USER_PLANS_COLLECTION,
                validator=USER_PLAN_VALIDATOR,
                validationLevel=validation_level,
                validationAction=validation_action,
            )
        else:
            raise
