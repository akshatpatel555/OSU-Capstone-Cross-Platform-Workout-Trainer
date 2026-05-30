# tests/backend/new_user_created.py

# test command:
# PYTHONPATH=. pytest tests/backend/new_user_created.py -v | tee test_results/new_user_created_results.txt

"""
Test: New user login creates MongoDB user record.

What this test verifies:
1. Calling POST /users/ensure with a new email creates a user in MongoDB.
2. The created MongoDB document has the expected fields.
3. Calling POST /users/ensure again with the same email returns the existing user
    instead of creating a duplicate.
"""

import os
import pytest
from httpx import AsyncClient, ASGITransport


# Use a separate test database
os.environ.setdefault("MONGODB_DB", "trainer_app_test")
os.environ.setdefault("MONGODB_USERS_COLLECTION", "users")


@pytest.mark.asyncio
async def test_new_user_login_creates_user_record_in_mongodb():
    """
    Simulates a first-time user login by calling /users/ensure.

    Expected result:
    - API returns success.
    - A user document is created in MongoDB.
    - The user document has the expected auth, profile, role, and status fields.
    - Calling the endpoint again does not create a duplicate user.
    """

    # Import after setting environment variables so the app uses the test DB.
    from backend.app.main import app
    from backend.app.database.client import get_db

    db = get_db()
    users_collection = db[os.getenv("MONGODB_USERS_COLLECTION", "users")]

    test_email = "firsttimeuser@example.com"

    # Clean up before the test in case a previous run failed halfway through.
    await users_collection.delete_many({"email": test_email})

    payload = {
        "email": test_email,
        "provider": "email",
        "provider_user_id": None,
        "display_name": "First Time User",
        "timezone": "America/Los_Angeles",
        "units": "imperial",
    }

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        # First call should create the user.
        response = await client.post("/users/ensure", json=payload)

        assert response.status_code == 200

        response_data = response.json()

        assert response_data["status"] == "success"
        assert "user" in response_data

        returned_user = response_data["user"]

        returned_user_id = returned_user.get("id") or returned_user.get("_id")
        assert returned_user_id is not None

        # Verify the user actually exists in MongoDB.
        created_user = await users_collection.find_one({"email": test_email})

        assert created_user is not None
        assert created_user["email"] == test_email
        assert created_user["display_name"] == "First Time User"

        # Auth fields
        assert created_user["auth"]["provider"] == "email"
        assert created_user["auth"].get("provider_user_id") is None

        # Profile fields
        assert created_user["profile"]["timezone"] == "America/Los_Angeles"
        assert created_user["profile"]["units"] == "imperial"

        # Default account fields
        assert created_user["status"] == "active"
        assert created_user["roles"] == ["user"]

        # These should exist for linking survey and plan data later.
        assert "latest_survey_id" in created_user
        assert "active_plan_id" in created_user

        # Timestamp fields should be created.
        assert "created_at" in created_user
        assert "updated_at" in created_user

        # Second call should return the existing user, not create a duplicate.
        second_response = await client.post("/users/ensure", json=payload)

        assert second_response.status_code == 200

        user_count = await users_collection.count_documents({"email": test_email})
        assert user_count == 1

    # Clean up after test.
    await users_collection.delete_many({"email": test_email})
