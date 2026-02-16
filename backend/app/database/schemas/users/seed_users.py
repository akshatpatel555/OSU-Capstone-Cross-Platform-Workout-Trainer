# backend/app/database/schemas/users/seed_users.py (used for testing)

import os
from dotenv import load_dotenv
from pymongo import MongoClient, UpdateOne

from backend.app.database.schemas.users.user_model import now_utc

load_dotenv()

MONGO_URI = os.getenv("MONGODB_URI")
DB_NAME = os.getenv("MONGODB_DB")
COLLECTION_NAME = os.getenv("MONGODB_USERS_COLLECTION")


SEED_USERS = [
    {
        "email": "testuser1@example.com",
        "display_name": "Test User 1",
        "auth": {"provider": "email", "provider_user_id": None},
        "profile": {"units": "imperial", "timezone": "America/Los_Angeles"},
        "preferences": {"include_cardio_default": True},
        "status": "active",
        "roles": ["user"],
    },
    {
        "email": "admin@example.com",
        "display_name": "Admin User",
        "auth": {"provider": "email", "provider_user_id": None},
        "profile": {"units": "imperial", "timezone": "America/Los_Angeles"},
        "preferences": {},
        "status": "active",
        "roles": ["admin"],
    },
]


def main():
    if not MONGO_URI:
        raise RuntimeError("Missing MONGODB_URI environment variable")
    if not DB_NAME:
        raise RuntimeError("Missing MONGODB_DB environment variable")
    if not COLLECTION_NAME:
        raise RuntimeError("Missing MONGODB_USERS_COLLECTION environment variable")

    print("MONGODB_URI = ", MONGO_URI)
    client = MongoClient(MONGO_URI)
    database = client[DB_NAME]
    users_collection = database[COLLECTION_NAME]

    # Unique email index
    users_collection.create_index("email", unique=True)

    # Unique OAuth provider id when present
    users_collection.create_index(
        [("auth.provider", 1), ("auth.provider_user_id", 1)],
        unique=True,
        partialFilterExpression={"auth.provider_user_id": {"$type": "string"}},
    )

    operations = []
    current_time = now_utc()

    for user in SEED_USERS:
        email = user.get("email")
        if not email:
            raise ValueError(f"Seed user missing email: {user}")

        normalized_email = email.lower()
        user["email"] = normalized_email

        operations.append(
            UpdateOne(
                {"email": normalized_email},
                {
                    "$set": {
                        **user,
                        "updated_at": current_time,
                    },
                    "$setOnInsert": {
                        "created_at": current_time,
                    },
                },
                upsert=True,
            )
        )

    if not operations:
        print("No users found to insert.")
        return

    result = users_collection.bulk_write(operations, ordered=False)
    print("Seed complete.")
    print(f"Inserted: {result.upserted_count}")
    print(f"Updated: {result.modified_count}")
    print(f"Matched: {result.matched_count}")


if __name__ == "__main__":
    main()
