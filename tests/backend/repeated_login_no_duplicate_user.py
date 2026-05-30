# tests/backend/repeated_login_no_duplicate_user.py

# test command:
# PYTHONPATH=. pytest tests/backend/repeated_login_no_duplicate_user.py -v | tee test_results/repeated_login_no_duplicate_user_results.txt

"""
Test: Logging in multiple times with the same account does not create duplicate user documents.

What this test verifies:
1. A first /users/ensure call creates a MongoDB user document.
2. Repeated /users/ensure calls with the same email return the same user.
3. The users collection contains only one document for that email.
"""

import os
import uuid

import pytest
from bson import ObjectId
from httpx import AsyncClient, ASGITransport


# Use a separate test database so this test does not touch normal app data.
os.environ.setdefault("MONGODB_DB", "trainer_app_test")
os.environ.setdefault("MONGODB_USERS_COLLECTION", "users")


@pytest.mark.asyncio
async def test_repeated_login_with_same_account_does_not_create_duplicate_users():
    """
    Simulates the same user logging in multiple times.

    Expected result:
    - First login creates the user.
    - Second login returns the existing user.
    - Third login returns the existing user.
    - MongoDB contains exactly one user document for the email.
    """

    # Import after setting environment variables so the app uses the test DB.
    from backend.app.main import app
    from backend.app.database.client import get_db

    db = get_db()
    users_collection = db[os.getenv("MONGODB_USERS_COLLECTION", "users")]

    unique_id = uuid.uuid4().hex[:8]
    test_email = f"repeatedlogin_{unique_id}@example.com"

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        login_payload = {
            "email": test_email,
            "provider": "email",
            "provider_user_id": None,
            "display_name": "Repeated Login Test User",
            "timezone": "America/Los_Angeles",
            "units": "imperial",
        }

        # Clean up before the test in case a previous run failed.
        await users_collection.delete_many({"email": test_email})

        # Step 1: First login should create the user.
        first_response = await client.post("/users/ensure", json=login_payload)

        assert first_response.status_code == 200

        first_data = first_response.json()
        assert first_data["status"] == "success"
        assert "user" in first_data

        first_user = first_data["user"]
        first_user_id = first_user.get("id") or first_user.get("_id")

        assert first_user_id is not None
        assert ObjectId.is_valid(first_user_id)

        user_count_after_first_login = await users_collection.count_documents(
            {"email": test_email}
        )

        assert user_count_after_first_login == 1

        # Step 2: Second login should not create a duplicate.
        second_response = await client.post("/users/ensure", json=login_payload)

        assert second_response.status_code == 200

        second_data = second_response.json()
        assert second_data["status"] == "success"
        assert "user" in second_data

        second_user = second_data["user"]
        second_user_id = second_user.get("id") or second_user.get("_id")

        assert second_user_id is not None
        assert ObjectId.is_valid(second_user_id)

        # The same MongoDB user should be returned.
        assert second_user_id == first_user_id

        user_count_after_second_login = await users_collection.count_documents(
            {"email": test_email}
        )

        assert user_count_after_second_login == 1

        # Step 3: Third login should still not create a duplicate.
        third_response = await client.post("/users/ensure", json=login_payload)

        assert third_response.status_code == 200

        third_data = third_response.json()
        assert third_data["status"] == "success"
        assert "user" in third_data

        third_user = third_data["user"]
        third_user_id = third_user.get("id") or third_user.get("_id")

        assert third_user_id is not None
        assert ObjectId.is_valid(third_user_id)

        # The same MongoDB user should still be returned.
        assert third_user_id == first_user_id

        user_count_after_third_login = await users_collection.count_documents(
            {"email": test_email}
        )

        assert user_count_after_third_login == 1

        # Step 4: Verify the stored document still has the expected fields.
        saved_user = await users_collection.find_one({"email": test_email})

        assert saved_user is not None
        assert saved_user["_id"] == ObjectId(first_user_id)
        assert saved_user["email"] == test_email
        assert saved_user["display_name"] == "Repeated Login Test User"
        assert saved_user["auth"]["provider"] == "email"
        assert saved_user["auth"].get("provider_user_id") is None
        assert saved_user["status"] == "active"
        assert saved_user["roles"] == ["user"]

    # Cleanup after test.
    await users_collection.delete_many({"email": test_email})
