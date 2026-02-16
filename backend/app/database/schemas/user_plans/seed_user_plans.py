# backend/app/database/schemas/user_plans/seed_user_plans.py

"""
seed_user_plans.py

Seed script for the `user_plans` collection.

This script:
1) Looks up users by email in the `users` collection.
2) Uses each user's `latest_survey_id` (if present) as `survey_id`.
3) Inserts (upserts) a user plan instance into `user_plans`.
4) Updates each user's `active_plan_id` to point to the seeded plan.

Run:
    python -m backend.app.database.schemas.user_plans.seed_user_plans
"""
import os
from datetime import datetime, timezone
from dotenv import load_dotenv
from pymongo import MongoClient, UpdateOne

load_dotenv()

MONGO_URI = os.getenv("MONGODB_URI")
DB_NAME = os.getenv("MONGODB_DB")
USERS_COLLECTION = os.getenv("MONGODB_USERS_COLLECTION", "users")
USER_PLANS_COLLECTION = os.getenv("MONGODB_USER_PLANS_COLLECTION", "user_plans")

if not USER_PLANS_COLLECTION:
    raise RuntimeError("Missing MONGODB_USER_PLANS_COLLECTION environment variable")

try:
    from bson import ObjectId
except Exception:
    ObjectId = None


def now_utc() -> datetime:
    return datetime.now(timezone.utc)

SEED_USER_PLANS = [
    {
        "user_email": "testuser1@example.com",
        "template_plan_id": "4day_upper_lower_split",
        "status": "active",
        "start_date": None,
        "current_week": 1,
        "current_day": 1,
        "source": "seed",
    },
    {
        "user_email": "admin@example.com",
        "template_plan_id": "3day_push_pull_legs",
        "status": "active",
        "start_date": None,
        "current_week": 1,
        "current_day": 1,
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
    plans = db[USER_PLANS_COLLECTION]

    # Indexes
    users.create_index("email", unique=True)
    plans.create_index("user_id")
    plans.create_index([("user_id", 1), ("status", 1)])

    current_time = now_utc()

    # 1) Upsert plans
    plan_upserts = []

    for entry in SEED_USER_PLANS:
        email = (entry.get("user_email") or "").lower().strip()
        if not email:
            raise ValueError(f"Seed plan missing user_email: {entry}")

        user_doc = users.find_one({"email": email}, {"_id": 1, "latest_survey_id": 1})
        if not user_doc:
            raise RuntimeError(
                f"User with email '{email}' not found. "
                f"Run seed_users first, or update SEED_USER_PLANS."
            )

        user_id = user_doc["_id"]
        latest_survey_id = user_doc.get("latest_survey_id")

        template_plan_id = entry.get("template_plan_id")
        if not template_plan_id:
            raise ValueError(f"Seed plan missing template_plan_id: {entry}")

        status = entry.get("status", "active")

        match_filter = {
            "user_id": user_id,
            "template_plan_id": template_plan_id,
            "source": entry.get("source", "seed"),
        }

        plan_doc = {
            "user_id": user_id,
            "survey_id": latest_survey_id,  # may be None
            "template_plan_id": template_plan_id,
            "status": status,
            "start_date": entry.get("start_date"),
            "end_date": None,
            "current_week": entry.get("current_week", 1),
            "current_day": entry.get("current_day", 1),
            "next_workout_key": None,
            "progress": {
                "total_workouts_completed": 0,
                "total_workouts_planned": None,
                "percent_complete": None,
            },
            "overrides": {"data": {}},
            "swaps": [],
            "schedule": None,
            "source": entry.get("source", "seed"),
            "updated_at": current_time,
        }

        plan_upserts.append(
            UpdateOne(
                match_filter,
                {
                    "$set": plan_doc,
                    "$setOnInsert": {"created_at": current_time},
                },
                upsert=True,
            )
        )

    if not plan_upserts:
        print("No user plans found to insert.")
        return

    result = plans.bulk_write(plan_upserts, ordered=False)
    print("User plan seed upserts complete.")
    print(f"Inserted (upserted): {result.upserted_count}")
    print(f"Updated: {result.modified_count}")
    print(f"Matched: {result.matched_count}")

    # 2) Update users.active_plan_id for each seeded user
    user_updates = []

    for entry in SEED_USER_PLANS:
        email = (entry.get("user_email") or "").lower().strip()
        user_doc = users.find_one({"email": email}, {"_id": 1})
        user_id = user_doc["_id"]

        match_filter = {
            "user_id": user_id,
            "template_plan_id": entry["template_plan_id"],
            "source": entry.get("source", "seed"),
        }
        plan_doc = plans.find_one(match_filter, {"_id": 1})
        if not plan_doc:
            raise RuntimeError(f"Failed to re-read seeded plan for email={email}")

        user_updates.append(
            UpdateOne(
                {"_id": user_id},
                {"$set": {"active_plan_id": plan_doc["_id"], "updated_at": current_time}},
            )
        )

    if user_updates:
        users_result = users.bulk_write(user_updates, ordered=False)
        print("User active_plan_id updates complete.")
        print(f"Modified users: {users_result.modified_count}")

    print("Seed complete.")


if __name__ == "__main__":
    main()