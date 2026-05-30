# tests/backend/survey_retake_creates_history.py

# test command:
# PYTHONPATH=. pytest tests/backend/survey_retake_creates_history.py -v | tee test_results/survey_retake_creates_history_results.txt


"""
Test: Retaking the survey creates a new survey document while keeping previous history.

What this test verifies:
1. A user is created through /users/ensure.
2. The user submits the survey once.
3. The user retakes/submits the survey again with different answers.
4. MongoDB contains two survey documents for the same user.
5. The original survey document is still present and unchanged.
6. The newest survey document contains the retake answers.
7. users.latest_survey_id points to the newest survey.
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
async def test_survey_retake_creates_new_survey_document_and_keeps_history():
    """
    Simulates a user retaking the survey.

    Expected result:
    - First survey is saved.
    - Second survey is saved as a separate document.
    - Both survey documents still exist.
    - The first survey keeps its original answers.
    - The second survey contains the updated retake answers.
    - users.latest_survey_id points to the second survey.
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
    test_email = f"surveyretake_{unique_id}@example.com"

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
            "display_name": "Survey Retake Test User",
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

        user_object_id = ObjectId(created_user_id)

        # Step 2: Submit the first survey.
        first_survey_payload = {
            "user_id": created_user_id,
            "name": "Survey Retake Test User",
            "experience_level": "Beginner",
            "goal": "Build muscle",
            "workout_duration_minutes": 60,
            "include_cardio": True,
            "workout_days_per_week": 4,
            "version": 1,
            "source": "pytest_original_survey",
        }

        first_response = await client.post("/survey", json=first_survey_payload)

        assert first_response.status_code == 200

        first_data = first_response.json()
        assert first_data["status"] == "success"

        first_survey_id = first_data["survey_id"]

        assert ObjectId.is_valid(first_survey_id)

        # Step 3: Retake the survey with different answers.
        second_survey_payload = {
            "user_id": created_user_id,
            "name": "Survey Retake Test User",
            "experience_level": "Advanced",
            "goal": "Lose weight",
            "workout_duration_minutes": 90,
            "include_cardio": False,
            "workout_days_per_week": 5,
            "version": 1,
            "source": "pytest_retake_survey",
        }

        second_response = await client.post("/survey", json=second_survey_payload)

        assert second_response.status_code == 200

        second_data = second_response.json()
        assert second_data["status"] == "success"

        second_survey_id = second_data["survey_id"]

        assert ObjectId.is_valid(second_survey_id)

        # Step 4: The retake should be a new document, not the same survey.
        assert second_survey_id != first_survey_id

        # Step 5: Verify both survey documents exist.
        first_saved_survey = await surveys_collection.find_one(
            {"_id": ObjectId(first_survey_id)}
        )
        second_saved_survey = await surveys_collection.find_one(
            {"_id": ObjectId(second_survey_id)}
        )

        assert first_saved_survey is not None
        assert second_saved_survey is not None

        # Step 6: Verify both surveys belong to the same user.
        assert first_saved_survey["user_id"] == user_object_id
        assert second_saved_survey["user_id"] == user_object_id

        # Step 7: Verify original survey data was preserved.
        assert first_saved_survey["experience_level"] == "Beginner"
        assert first_saved_survey["goal"] == "Build muscle"
        assert first_saved_survey["workout_duration_minutes"] == 60
        assert first_saved_survey["include_cardio"] is True
        assert first_saved_survey["workout_days_per_week"] == 4
        assert first_saved_survey["source"] == "pytest_original_survey"

        # Step 8: Verify retake survey contains the new answers.
        assert second_saved_survey["experience_level"] == "Advanced"
        assert second_saved_survey["goal"] == "Lose weight"
        assert second_saved_survey["workout_duration_minutes"] == 90
        assert second_saved_survey["include_cardio"] is False
        assert second_saved_survey["workout_days_per_week"] == 5
        assert second_saved_survey["source"] == "pytest_retake_survey"

        # Step 9: Verify there are exactly two survey docs for this user.
        survey_count = await surveys_collection.count_documents(
            {"user_id": user_object_id}
        )

        assert survey_count == 2

        # Step 10: Verify users.latest_survey_id points to the retake survey.
        saved_user = await users_collection.find_one({"_id": user_object_id})

        assert saved_user is not None
        assert saved_user["latest_survey_id"] == ObjectId(second_survey_id)
        assert saved_user["latest_survey_id"] != ObjectId(first_survey_id)

    # Cleanup after test.
    if created_user_id and ObjectId.is_valid(created_user_id):
        user_object_id = ObjectId(created_user_id)

        await surveys_collection.delete_many({"user_id": user_object_id})
        await plans_collection.delete_many({"user_id": user_object_id})
        await users_collection.delete_many({"_id": user_object_id})

    await users_collection.delete_many({"email": test_email})
