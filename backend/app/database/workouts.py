"""
Module for managing MongoDB 'workouts' collection.
"""
import asyncio
import json
from pathlib import Path
from app.database.client import get_db

# Workout templates
WORKOUTS = [
    {
        "_id": "2day_upper_lower",
        "name": "2-Day Program (Upper/Lower)",
        "days_per_week": 2,
        "version": 1,
        "schedule": [
            {"day": 1, "focus": "Upper Body"},
            {"day": 2, "focus": "Lower Body"}
        ],
        "description": "Ideal for busy schedules. Emphasizes compound lifts and overall balance."
    },
    {
        "_id": "2day_full_body_cardio",
        "name": "2-Day Program (Full body/Cardio)",
        "days_per_week": 2,
        "version": 1,
        "schedule": [
            {"day": 1, "focus": "Full Body"},
            {"day": 2, "focus": "Cardio"}
        ],
        "description": "Ideal for busy schedules. Emphasizes full body workouts and cardio."
    },
    {
        "_id": "3day_upper_cardio_lower",
        "name": "3-Day Program (Upper/Cardio/Lower)",
        "days_per_week": 3,
        "version": 1,
        "schedule": [
            {"day": 1, "focus": "Upper Body"},
            {"day": 2, "focus": "Cardio"},
            {"day": 3, "focus": "Lower Body"}
        ],
        "description": "Combines resistance training with cardio to support endurance and fat loss."
    },
    {
        "_id": "4day_upper_lower_split",
        "name": "4-Day Program (Upper/Lower Split)",
        "days_per_week": 4,
        "version": 1,
        "schedule": [
            {"day": 1, "focus": "Upper Body"},
            {"day": 2, "focus": "Lower Body"},
            {"day": 3, "focus": "Upper Body"},
            {"day": 4, "focus": "Lower Body"}
        ],
        "description": "Traditional Upper/Lower strength split to maximize recovery and progressive overload."
    },
    {
        "_id": "4day_full_cardio_alt",
        "name": "4-Day Program (Full Body/Cardio Alternating)",
        "days_per_week": 4,
        "version": 2,
        "schedule": [
            {"day": 1, "focus": "Full Body"},
            {"day": 2, "focus": "Cardio"},
            {"day": 3, "focus": "Full Body"},
            {"day": 4, "focus": "Cardio"}
        ],
        "description": "Combines full body strength and conditioning for balanced endurance and toning."
    },
    {
        "_id": "5day_push_pull_legs",
        "name": "5-Day Program (Push/Pull/Legs/Upper/Lower)",
        "days_per_week": 5,
        "version": 1,
        "schedule": [
            {"day": 1, "focus": "Push"},
            {"day": 2, "focus": "Pull"},
            {"day": 3, "focus": "Legs"},
            {"day": 4, "focus": "Upper Body"},
            {"day": 5, "focus": "Lower Body"}
        ],
        "description": "Five-day split designed for intermediate lifters focused on strength and muscle balance."
    },
    {
        "_id": "5day_upper_lower_cardio",
        "name": "5-Day Program (Upper/Lower/Cardio Hybrid)",
        "days_per_week": 5,
        "version": 2,
        "schedule": [
            {"day": 1, "focus": "Upper Body"},
            {"day": 2, "focus": "Lower Body"},
            {"day": 3, "focus": "Cardio"},
            {"day": 4, "focus": "Upper Body"},
            {"day": 5, "focus": "Lower Body"}
        ],
        "description": "Mixes resistance and cardio for overall fitness, ideal for weight loss phases."
    },
    {
        "_id": "6day_push_pull_legs_cardio_upper_lower",
        "name": "6-Day Program (Push/Pull/Legs/Cardio/Upper/Lower)",
        "days_per_week": 6,
        "version": 1,
        "schedule": [
            {"day": 1, "focus": "Push"},
            {"day": 2, "focus": "Pull"},
            {"day": 3, "focus": "Legs"},
            {"day": 4, "focus": "Cardio"},
            {"day": 5, "focus": "Upper Body"},
            {"day": 6, "focus": "Lower Body"}
        ],
        "description": "Advanced 6-day routine combining strength, hypertrophy, and conditioning."
    }
]


async def apply_validator_and_seed():
    """
    Apply JSON schema validator and seed workout templates.
    """
    db = get_db()

    schema_path = Path(__file__).parent / "schemas" / "workout_schema.json"
    with schema_path.open() as f:
        validator = json.load(f)

    await db.command({
        "collMod": "workouts",
        "validator": validator,
        "validationLevel": "strict"
    })
    print("Applied validator to 'workouts' (strict).")

    await db["workouts"].create_index("days_per_week")
    await db["workouts"].create_index([("days_per_week", 1), ("version", 1)])

    for doc in WORKOUTS:
        await db["workouts"].update_one({"_id": doc["_id"]}, {"$setOnInsert": doc}, upsert=True)

    count = await db["workouts"].count_documents({})
    print(f"Seeded/ensured workout templates. Count now: {count}")

if __name__ == "__main__":
    asyncio.run(apply_validator_and_seed())
