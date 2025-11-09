"""
Module for testing MongoDB connection.
"""
import os
import asyncio
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import ServerSelectionTimeoutError, OperationFailure

load_dotenv()

URI = os.getenv("MONGODB_URI")
DB_NAME = os.getenv("MONGODB_DB", "trainer_app")

assert URI, "Missing MONGODB_URI in .env"
assert DB_NAME, "Missing/empty MONGODB_DB in .env"

async def main():
    """
    Run MongoDB connectivity and validation tests.
    """
    print(f"Using DB: {DB_NAME}")
    client = AsyncIOMotorClient(URI, serverSelectionTimeoutMS=5000)
    db = client[DB_NAME]

    # Verify network/DNS/auth
    try:
        await client.admin.command("ping")
        print("Ping ok: Atlas reachable and auth works.")
    except ServerSelectionTimeoutError as e:
        print("Could not reach MongoDB cluster. Check IP allowlist, URI, and internet.")
        raise
    except OperationFailure as e:
        print("Authentication/permission failure. Check username/password/roles.")
        raise

    # Verify read/write in a test collection (health)
    await db["_health"].insert_one({"ping": "ok"})
    doc = await db["_health"].find_one({"ping": "ok"})
    print("Round-trip insert/find:", doc is not None)

    # Verify workouts collection exists and has data
    try:
        count = await db["workouts"].count_documents({})
        print(f"workouts collection present. Document count: {count}")
    except Exception as e:
        print("Could not query 'workouts' collection (not created yet?).", e)

    # Try inserting an invalid workout to test if validator works
    # Expect a write error because days_per_week=7 is not allowed by the schema.
    try:
        await db["workouts"].insert_one({
            "_id": "__validator_probe",
            "name": "Invalid Plan",
            "days_per_week": 7,
            "version": 1,
            "schedule": [{"day": 1, "focus": "Upper Body"}]
        })
        print("Unexpected: invalid workout insert succeeded (is validator applied?)")
        # Clean up if it slipped through
        await db["workouts"].delete_one({"_id": "__validator_probe"})
    except Exception:
        print("Validator enforced: invalid workout was rejected.")

    # Clean up test
    await db["_health"].delete_many({"ping": "ok"})

if __name__ == "__main__":
    asyncio.run(main())
