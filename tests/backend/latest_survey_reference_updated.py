# tests/backend/latest_survey_reference_updated.py

# test command:
# PYTHONPATH=. pytest tests/backend/latest_survey_reference_updated.py -v | tee test_results/latest_survey_reference_updated_results.txt


"""
Test: After a user submits a survey, the users document is updated with
the newest survey reference.

What this test verifies:
1. A user is created through /users/ensure.
2. The user submits an initial survey.
3. users.latest_survey_id points to the first survey.
4. The same user submits a second survey.
5. users.latest_survey_id is updated to point to the second/newest survey.
6. Both survey documents still exist in user_surveys as history.
"""

import os
import uuid

import pytest
from bson import ObjectId
from httpx import AsyncClient, ASGITransport


# Use a separate test database so this test does not touch normal app data.
os.environ.setdefault("MONGODB_DB", "trainer_app_test")
os.environ.setdefault("MONGODB_USERS_COLLECTION", "users")
os.environ.setdefault("MONGODB_USERS_SURVEY_COLLECTION", "user_surveys")
os.environ.setdefault("MONGODB_USER_PLANS_COLLECTION", "user_plans")


@pytest.mark.asyncio
async def test_user_latest_survey_id_updates_to_newest_survey_submission():
    """
    Simulates a survey retake.

    Expected result:
    - First survey is saved.
    - users.latest_survey_id points to the first survey.
    - Second survey is saved.
    - users.latest_survey_id changes to point to the second survey.
    - Both surveys remain in the user_surveys collection.
    """

    # Import after setting environment variables so the app uses the test DB.
    from backend.app.main import app
    from backend.app.database.client import get_db

    db = get_db()

    users_collection = db[os.getenv("MONGODB_USERS_COLLECTION", "users")]
    surveys_collection = db[
        os.getenv("MONGODB_USERS_SURVEY_COLLECTION", "user_surveys")
    ]
    plans_collection = db[
        os.getenv("MONGODB_USER_PLANS_COLLECTION", "user_plans")
    ]

    unique_id = uuid.uuid4().hex[:8]
    test_email = f"latestsurvey_{unique_id}@example.com"

    created_user_id = None

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        # Step 1: Create a user.
        ensure_payload = {
            "email": test_email,
            "provider": "email",
            "provider_user_id": None,
            "display_name": "Latest Survey Test User",
            "timezone": "America/Los_Angeles",
            "units": "imperial",
        }

        ensure_response = await client.post("/users/ensure", json=ensure_payload)

        assert ensure_response.status_code == 200

        ensure_data = ensure_response.json()
        assert ensure_data["status"] == "success"

        returned_user = ensure_data["user"]
        created_user_id = returned_user.get("id") or returned_user.get("_id")

        assert created_user_id is not None
        assert ObjectId.is_valid(created_user_id)

        # Step 2: Submit the first survey.
        first_survey_payload = {
            "user_id": created_user_id,
            "name": "Latest Survey Test User",
            "experience_level": "Beginner",
            "goal": "Build muscle",
            "workout_duration_minutes": 60,
            "include_cardio": True,
            "workout_days_per_week": 4,
            "version": 1,
            "source": "pytest_first_survey",
        }

        first_survey_response = await client.post(
            "/survey",
            json=first_survey_payload,
        )

        assert first_survey_response.status_code == 200

        first_survey_data = first_survey_response.json()
        assert first_survey_data["status"] == "success"

        first_survey_id = first_survey_data["survey_id"]

        assert ObjectId.is_valid(first_survey_id)

        # Step 3: Verify users.latest_survey_id points to the first survey.
        user_after_first_survey = await users_collection.find_one(
            {"_id": ObjectId(created_user_id)}
        )

        assert user_after_first_survey is not None
        assert user_after_first_survey["latest_survey_id"] == ObjectId(first_survey_id)

        # Step 4: Submit a second survey with different values.
        second_survey_payload = {
            "user_id": created_user_id,
            "name": "Latest Survey Test User",
            "experience_level": "Advanced",
            "goal": "Lose weight",
            "workout_duration_minutes": 90,
            "include_cardio": False,
            "workout_days_per_week": 5,
            "version": 1,
            "source": "pytest_second_survey",
        }

        second_survey_response = await client.post(
            "/survey",
            json=second_survey_payload,
        )

        assert second_survey_response.status_code == 200

        second_survey_data = second_survey_response.json()
        assert second_survey_data["status"] == "success"

        second_survey_id = second_survey_data["survey_id"]

        assert ObjectId.is_valid(second_survey_id)

        # Make sure the second survey is actually a different document.
        assert second_survey_id != first_survey_id

        # Step 5: Verify users.latest_survey_id now points to the second survey.
        user_after_second_survey = await users_collection.find_one(
            {"_id": ObjectId(created_user_id)}
        )

        assert user_after_second_survey is not None
        assert user_after_second_survey["latest_survey_id"] == ObjectId(second_survey_id)
        assert user_after_second_survey["latest_survey_id"] != ObjectId(first_survey_id)

        # Step 6: Verify both surveys still exist as history.
        first_saved_survey = await surveys_collection.find_one(
            {"_id": ObjectId(first_survey_id)}
        )
        second_saved_survey = await surveys_collection.find_one(
            {"_id": ObjectId(second_survey_id)}
        )

        assert first_saved_survey is not None
        assert second_saved_survey is not None

        assert first_saved_survey["source"] == "pytest_first_survey"
        assert second_saved_survey["source"] == "pytest_second_survey"

        # Confirm the newest survey contains the updated answers.
        assert second_saved_survey["experience_level"] == "Advanced"
        assert second_saved_survey["goal"] == "Lose weight"
        assert second_saved_survey["workout_duration_minutes"] == 90
        assert second_saved_survey["include_cardio"] is False
        assert second_saved_survey["workout_days_per_week"] == 5

    # Cleanup after test.
    if created_user_id and ObjectId.is_valid(created_user_id):
        user_object_id = ObjectId(created_user_id)

        await surveys_collection.delete_many({"user_id": user_object_id})
        await plans_collection.delete_many({"user_id": user_object_id})
        await users_collection.delete_many({"_id": user_object_id})

    await users_collection.delete_many({"email": test_email})
