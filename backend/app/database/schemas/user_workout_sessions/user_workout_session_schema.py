# backend/app/database/schemas/user_workout_sessions/user_workout_session_schema.py
"""
user_workout_session_schema.py

MongoDB JSON Schema validator for the `user_workout_sessions` collection.

This enforces the document shape at the database level so bad writes
can't slip in even if API validation is bypassed.

Notes:
- `user_id` and optional `plan_instance_id` are ObjectId references.
- `exercise_id` is a stable string key referencing exercises.exercise_id.
- `date`, `created_at`, `updated_at` are BSON dates.
"""
from __future__ import annotations
import os
from typing import Any, Dict
from dotenv import load_dotenv
from pymongo.errors import OperationFailure
from backend.app.database.client import get_db

load_dotenv()

USER_WORKOUTS_COLLECTION = os.getenv("MONGODB_USER_WORKOUTS_COLLECTION", "user_workout_sessions")
if not USER_WORKOUTS_COLLECTION:
    raise RuntimeError("MONGODB_USER_WORKOUTS_COLLECTION is not set in environment variables.")


USER_WORKOUT_SESSION_VALIDATOR: Dict[str, Any] = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": [
            "user_id",
            "date",
            "exercises",
            "created_at",
            "updated_at",
        ],
        "additionalProperties": False,
        "properties": {
            "_id": {"bsonType": "objectId"},

            "user_id": {"bsonType": "objectId", "description": "Owning user _id"},
            "plan_instance_id": {
                "bsonType": ["objectId", "null"],
                "description": "Optional user_plans._id reference",
            },

            "date": {"bsonType": "date", "description": "Workout completion timestamp"},

            "workout_key": {"bsonType": ["string", "null"], "minLength": 1},
            "workout_label": {"bsonType": ["string", "null"], "minLength": 1},

            "duration_minutes": {"bsonType": ["int", "null"], "minimum": 0},
            "notes": {"bsonType": ["string", "null"], "maxLength": 5000},

            "exercises": {
                "bsonType": "array",
                "description": "List of performed exercises",
                "items": {
                    "bsonType": "object",
                    "required": ["exercise_id", "sets"],
                    "additionalProperties": False,
                    "properties": {
                        "exercise_id": {
                            "bsonType": "string",
                            "minLength": 1,
                            "description": "References exercises.exercise_id",
                        },
                        "notes": {"bsonType": ["string", "null"], "maxLength": 2000},
                        "sets": {
                            "bsonType": "array",
                            "items": {
                                "bsonType": "object",
                                "required": ["reps", "weight", "completed"],
                                "additionalProperties": False,
                                "properties": {
                                    "reps": {"bsonType": "int", "minimum": 0},
                                    "weight": {"bsonType": ["double", "int"], "minimum": 0},
                                    "rpe": {"bsonType": ["double", "int", "null"], "minimum": 0, "maximum": 10},
                                    "rir": {"bsonType": ["int", "null"], "minimum": 0, "maximum": 10},
                                    "completed": {"bsonType": "bool"},
                                },
                            },
                        },
                    },
                },
            },

            "totals": {
                "bsonType": ["object", "null"],
                "additionalProperties": False,
                "properties": {
                    "total_sets": {"bsonType": ["int", "null"], "minimum": 0},
                    "total_reps": {"bsonType": ["int", "null"], "minimum": 0},
                    "total_volume": {"bsonType": ["double", "int", "null"], "minimum": 0},
                },
            },

            "created_at": {"bsonType": "date"},
            "updated_at": {"bsonType": "date"},
        },
    }
}


async def apply_user_workout_session_schema_validation(
    validation_level: str = "moderate",
    validation_action: str = "error",
) -> None:
    """
    Apply the schema validator to the user_workout_sessions collection.

    If the collection doesn't exist yet, it will be created with the validator applied.
    """
    database = get_db()

    try:
        await database.command(
            {
                "collMod": USER_WORKOUTS_COLLECTION,
                "validator": USER_WORKOUT_SESSION_VALIDATOR,
                "validationLevel": validation_level,
                "validationAction": validation_action,
            }
        )
    except OperationFailure as operation_failure:
        message = str(operation_failure)
        if "NamespaceNotFound" in message or "ns not found" in message:
            await database.create_collection(
                USER_WORKOUTS_COLLECTION,
                validator=USER_WORKOUT_SESSION_VALIDATOR,
                validationLevel=validation_level,
                validationAction=validation_action,
            )
        else:
            raise
