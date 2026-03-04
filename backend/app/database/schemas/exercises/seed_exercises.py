# backend/app/database/schemas/exercises/seed_exercises.py
import os
from dotenv import load_dotenv
from pymongo import MongoClient, UpdateOne
from backend.app.database.schemas.exercises import ALL_EXERCISES

load_dotenv()

MONGO_URI = os.getenv("MONGODB_URI")
DB_NAME = os.getenv("MONGODB_DB")
COLLECTION_NAME = os.getenv("MONGODB_EXERCISE_COLLECTION")

def main():
    if not MONGO_URI:
        raise RuntimeError("Missing MONGODB_URI environment variable")

    print("MONGODB_URI = ", MONGO_URI)
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    collection = db[COLLECTION_NAME]

    collection.create_index("exercise_id", unique=True)

    operations = []
    for exercise in ALL_EXERCISES:
        exercise_id = exercise.get("exercise_id")
        if not exercise_id:
            raise ValueError(f"Exercise missing exercise_id: {exercise}")

        operations.append(
            UpdateOne(
                {"exercise_id": exercise_id},
                {"$set": exercise},
                upsert=True,
            )
        )

    if not operations:
        print("No exercises found to insert.")
        return

    result = collection.bulk_write(operations, ordered=False)
    print("Seed complete.")
    print(f"Inserted: {result.upserted_count}")
    print(f"Updated: {result.modified_count}")
    print(f"Matched: {result.matched_count}")

if __name__ == "__main__":
    main()
