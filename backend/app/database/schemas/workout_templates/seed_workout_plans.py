# backend/app/database/schemas/workout_templates/seed_workout_plans.py

import os
from dotenv import load_dotenv
from pymongo import MongoClient, UpdateOne
from backend.app.database.schemas.workout_templates import ALL_WORKOUT_TEMPLATES

load_dotenv()

MONGO_URI = os.getenv("MONGODB_URI")
DB_NAME = os.getenv("MONGODB_DB")
COLLECTION_NAME = os.getenv("MONGODB_WORKOUT_TEMPLATE_COLLECTION")

def main():
    if not MONGO_URI:
        raise RuntimeError("Missing MONGODB_URI environment variable")

    print("MONGODB_URI = ", MONGO_URI)
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    collection = db[COLLECTION_NAME]

    collection.create_index("workout_plan_id", unique=True)

    operations = []
    for plan in ALL_WORKOUT_TEMPLATES:
        plan_id = plan.get("workout_plan_id")
        if not plan_id:
            raise ValueError(f"Workout plan missing workout_plan_id: {plan}")

        operations.append(
            UpdateOne(
                {"workout_plan_id": plan_id},
                {"$set": plan},
                upsert=True,
            )
        )

    if not operations:
        print("No workout templates found to insert.")
        return

    result = collection.bulk_write(operations, ordered=False)
    print("Seed complete.")
    print(f"Inserted: {result.upserted_count}")
    print(f"Updated: {result.modified_count}")
    print(f"Matched: {result.matched_count}")

if __name__ == "__main__":
    main()
