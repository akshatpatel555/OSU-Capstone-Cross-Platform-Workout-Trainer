# backend/app/database/schemas/user_workout_sessions/seed_user_workout_session.py
"""
seed_user_workout_sessions.py

Seed script for the `user_workout_sessions` collection.

This script:
1) Looks up users by email in the `users` collection.
2) Looks up each user's active_plan_id (optional) to store as plan_instance_id.
3) Inserts (upserts) a couple example workout sessions referencing existing exercises.

Prereqs:
- Seed exercises first (seed_exercises.py)
- Seed users and user_plans first (seed_users.py, seed_user_plans.py)

Run:
    python -m backend.app.database.schemas.user_workout_sessions.seed_user_workout_sessions
"""
import os
from datetime import datetime, timezone
from dotenv import load_dotenv
from pymongo import MongoClient, UpdateOne

load_dotenv()

MONGO_URI = os.getenv("MONGODB_URI")
DB_NAME = os.getenv("MONGODB_DB")

USERS_COLLECTION = os.getenv("MONGODB_USERS_COLLECTION", "users")
EXERCISES_COLLECTION = os.getenv("MONGODB_EXERCISE_COLLECTION", "exercises")
USER_WORKOUTS_COLLECTION = os.getenv("MONGODB_USER_WORKOUTS_COLLECTION", "user_workout_sessions")

if not USER_WORKOUTS_COLLECTION:
    raise RuntimeError("Missing MONGODB_USER_WORKOUTS_COLLECTION environment variable")

try:
    from bson import ObjectId
except Exception:
    ObjectId = None


def now_utc() -> datetime:
    return datetime.now(timezone.utc)

SEED_SESSIONS = [
    {
        "user_email": "testuser1@example.com",
        "date": "2026-01-01T18:00:00Z",
        "workout_key": "upper_body",
        "workout_label": "Upper Body",
        "duration_minutes": 55,
        "notes": "Felt solid. Increased weight on press.",
        "exercises": [
            {
                "exercise_id": "barbell_bench_press",
                "sets": [
                    {"reps": 8, "weight": 135, "rpe": 8, "completed": True},
                    {"reps": 8, "weight": 135, "rpe": 8.5, "completed": True},
                    {"reps": 7, "weight": 135, "rpe": 9, "completed": True},
                ],
            },
            {
                "exercise_id": "lat_pulldown",
                "sets": [
                    {"reps": 10, "weight": 115, "rir": 2, "completed": True},
                    {"reps": 10, "weight": 115, "rir": 1, "completed": True},
                ],
            },
        ],
    },
    {
        "user_email": "admin@example.com",
        "date": "2026-01-03T19:30:00Z",
        "workout_key": "legs",
        "workout_label": "Legs",
        "duration_minutes": 70,
        "notes": "Tough session. Need more warm-up.",
        "exercises": [
            {
                "exercise_id": "back_squat",
                "sets": [
                    {"reps": 5, "weight": 185, "rpe": 8, "completed": True},
                    {"reps": 5, "weight": 185, "rpe": 8.5, "completed": True},
                    {"reps": 4, "weight": 185, "rpe": 9.5, "completed": True},
                ],
            }
        ],
    },
]


def _parse_iso(dt_str: str) -> datetime:
    if dt_str.endswith("Z"):
        dt_str = dt_str[:-1] + "+00:00"
    return datetime.fromisoformat(dt_str)


def main():
    if not MONGO_URI:
        raise RuntimeError("Missing MONGODB_URI environment variable")
    if not DB_NAME:
        raise RuntimeError("Missing MONGODB_DB environment variable")
    if ObjectId is None:
        raise RuntimeError("bson.ObjectId is not available. Ensure pymongo/bson is installed.")

    print("MONGODB_URI = ", MONGO_URI)
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]

    users = db[USERS_COLLECTION]
    exercises = db[EXERCISES_COLLECTION]
    sessions = db[USER_WORKOUTS_COLLECTION]

    # Indexes
    users.create_index("email", unique=True)
    exercises.create_index("exercise_id", unique=True)
    sessions.create_index([("user_id", 1), ("date", -1)])
    sessions.create_index("plan_instance_id")

    # Validate that referenced exercise_ids exist
    exercise_ids_needed = sorted(
        {ex["exercise_id"] for s in SEED_SESSIONS for ex in (s.get("exercises") or []) if ex.get("exercise_id")}
    )
    existing = set(doc["exercise_id"] for doc in exercises.find({"exercise_id": {"$in": exercise_ids_needed}}, {"exercise_id": 1}))
    missing = [eid for eid in exercise_ids_needed if eid not in existing]
    if missing:
        raise RuntimeError(
            "Seed sessions reference exercise_id(s) that do not exist in the exercises collection: "
            f"{missing}\n"
            "Update SEED_SESSIONS to match your seeded exercise_id values."
        )

    current_time = now_utc()
    operations = []

    for entry in SEED_SESSIONS:
        email = (entry.get("user_email") or "").lower().strip()
        if not email:
            raise ValueError(f"Seed session missing user_email: {entry}")

        user_doc = users.find_one({"email": email}, {"_id": 1, "active_plan_id": 1})
        if not user_doc:
            raise RuntimeError(f"User with email '{email}' not found. Run seed_users first.")

        user_id = user_doc["_id"]
        plan_instance_id = user_doc.get("active_plan_id")  # may be None

        session_date = _parse_iso(entry["date"])

        match_filter = {
            "user_id": user_id,
            "date": session_date,
            "workout_key": entry.get("workout_key"),
        }

        session_doc = {
            "user_id": user_id,
            "plan_instance_id": plan_instance_id,
            "date": session_date,
            "workout_key": entry.get("workout_key"),
            "workout_label": entry.get("workout_label"),
            "duration_minutes": entry.get("duration_minutes"),
            "notes": entry.get("notes"),
            "exercises": entry.get("exercises", []),
            "totals": entry.get("totals"),
            "updated_at": current_time,
        }

        operations.append(
            UpdateOne(
                match_filter,
                {
                    "$set": session_doc,
                    "$setOnInsert": {"created_at": current_time},
                },
                upsert=True,
            )
        )

    if not operations:
        print("No workout sessions found to insert.")
        return

    result = sessions.bulk_write(operations, ordered=False)
    print("Workout session seed upserts complete.")
    print(f"Inserted (upserted): {result.upserted_count}")
    print(f"Updated: {result.modified_count}")
    print(f"Matched: {result.matched_count}")
    print("Seed complete.")


if __name__ == "__main__":
    main()
