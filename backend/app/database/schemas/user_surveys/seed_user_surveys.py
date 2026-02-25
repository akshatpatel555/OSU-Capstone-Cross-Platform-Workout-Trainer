# backend/app/database/schemas/user_surveys/seed_user_surveys.py

"""
Seed script for the `user_surveys` collection.

This script:
1) Looks up users by email in the `users` collection.
2) Inserts (upserts) survey documents for those users into `user_surveys`.
3) Updates each user's `latest_survey_id` to point to the seeded survey doc.

Run:
    python -m backend.app.database.schemas.user_surveys.seed_user_surveys
"""

import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from pymongo import MongoClient, UpdateOne

load_dotenv()

MONGO_URI = os.getenv("MONGODB_URI")
DB_NAME = os.getenv("MONGODB_DB")
USERS_COLLECTION = os.getenv("MONGODB_USERS_COLLECTION")
SURVEYS_COLLECTION = os.getenv("MONGODB_USERS_SURVEY_COLLECTION", "user_surveys")

if not SURVEYS_COLLECTION:
    raise RuntimeError("Missing MONGODB_USERS_SURVEY_COLLECTION environment variable")

try:
    from bson import ObjectId
except Exception:
    ObjectId = None


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


# Seed surveys mapped by user email
SEED_SURVEYS = [
    {
        "user_email": "testuser1@example.com",
        "name": "Test User 1",
        "experience_level": "Beginner",
        "goal": "Build muscle",
        "workout_duration_minutes": 60,
        "include_cardio": True,
        "workout_days_per_week": 4,
        "version": 1,
        "source": "seed",
    },
    {
        "user_email": "admin@example.com",
        "name": "Admin User",
        "experience_level": "Intermediate",
        "goal": "Tone muscle",
        "workout_duration_minutes": 90,
        "include_cardio": False,
        "workout_days_per_week": 3,
        "version": 1,
        "source": "seed",
    },
]


def main():
    if not MONGO_URI:
        raise RuntimeError("Missing MONGODB_URI environment variable")
    if not DB_NAME:
        raise RuntimeError("Missing MONGODB_DB environment variable")
    if not USERS_COLLECTION:
        raise RuntimeError("Missing MONGODB_USERS_COLLECTION environment variable")

    if ObjectId is None:
        raise RuntimeError("bson.ObjectId is not available. Ensure pymongo/bson is installed.")

    print("MONGODB_URI = ", MONGO_URI)
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]

    users = db[USERS_COLLECTION]
    surveys = db[SURVEYS_COLLECTION]

    users.create_index("email", unique=True)
    surveys.create_index("user_id")
    surveys.create_index([("user_id", 1), ("created_at", -1)])

    current_time = now_utc()

    survey_upserts = []
    user_updates = []

    for entry in SEED_SURVEYS:
        email = (entry.get("user_email") or "").lower().strip()
        if not email:
            raise ValueError(f"Seed survey missing user_email: {entry}")

        user_doc = users.find_one({"email": email}, {"_id": 1})
        if not user_doc:
            raise RuntimeError(
                f"User with email '{email}' not found. "
                f"Run seed_users first, or update SEED_SURVEYS."
            )

        user_id = user_doc["_id"]

        match_filter = {"user_id": user_id, "version": entry.get("version", 1), "source": entry.get("source", "seed")}

        survey_doc = {
            "user_id": user_id,
            "name": entry["name"],
            "experience_level": entry["experience_level"],
            "goal": entry["goal"],
            "workout_duration_minutes": int(entry["workout_duration_minutes"]),
            "include_cardio": bool(entry["include_cardio"]),
            "workout_days_per_week": int(entry["workout_days_per_week"]),
            "version": int(entry.get("version", 1)),
            "source": entry.get("source", "seed"),
            "updated_at": current_time,
        }

        survey_upserts.append(
            UpdateOne(
                match_filter,
                {
                    "$set": survey_doc,
                    "$setOnInsert": {"created_at": current_time},
                },
                upsert=True,
            )
        )

    if not survey_upserts:
        print("No surveys found to insert.")
        return

    # 1) Upsert surveys
    result = surveys.bulk_write(survey_upserts, ordered=False)
    print("Survey seed upserts complete.")
    print(f"Inserted (upserted): {result.upserted_count}")
    print(f"Updated: {result.modified_count}")
    print(f"Matched: {result.matched_count}")

    # 2) For each seeded survey entry, re-read the survey _id and update users.latest_survey_id
    for entry in SEED_SURVEYS:
        email = (entry.get("user_email") or "").lower().strip()
        user_doc = users.find_one({"email": email}, {"_id": 1})
        user_id = user_doc["_id"]

        match_filter = {"user_id": user_id, "version": entry.get("version", 1), "source": entry.get("source", "seed")}
        survey_doc = surveys.find_one(match_filter, {"_id": 1})
        if not survey_doc:
            raise RuntimeError(f"Failed to re-read seeded survey for email={email}")

        user_updates.append(
            UpdateOne(
                {"_id": user_id},
                {"$set": {"latest_survey_id": survey_doc["_id"], "updated_at": current_time}},
            )
        )

    if user_updates:
        users_result = users.bulk_write(user_updates, ordered=False)
        print("User latest_survey_id updates complete.")
        print(f"Modified users: {users_result.modified_count}")

    print("Seed complete.")


if __name__ == "__main__":
    main()
