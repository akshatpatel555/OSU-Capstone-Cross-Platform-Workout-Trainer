# tests/backend/survey_saved.py

# test command:
# PYTHONPATH=. pytest tests/backend/survey_saved.py -v | tee test_results/survey_saved_results.txt


"""
Test: Survey submission saves survey response in MongoDB.

What this test verifies:
1. A test user can be created through /users/ensure.
2. Calling POST /survey saves the survey in user_surveys.
3. The saved survey contains the expected survey answers.
4. The users collection is updated with latest_survey_id.
5. A user_plans document is created and users.active_plan_id is updated.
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
async def test_user_survey_submission_is_saved_correctly_in_mongodb():
    """
    Simulates a user submitting the onboarding survey.

    Expected result:
    - API returns success.
    - A survey document is inserted into user_surveys.
    - The saved survey fields match the request payload.
    - users.latest_survey_id points to the new survey.
    - A user plan is created from the survey.
    - users.active_plan_id points to the created plan.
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
    test_email = f"surveyuser_{unique_id}@example.com"

    created_user_id = None
    created_survey_id = None
    created_plan_id = None

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        # Step 1: Create a user, because /survey requires a real Mongo user_id.
        ensure_payload = {
            "email": test_email,
            "provider": "email",
            "provider_user_id": None,
            "display_name": "Survey Test User",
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

        # Step 2: Submit the survey.
        survey_payload = {
            "user_id": created_user_id,
            "name": "Survey Test User",
            "experience_level": "Intermediate",
            "goal": "Build muscle",
            "workout_duration_minutes": 60,
            "include_cardio": True,
            "workout_days_per_week": 4,
            "version": 1,
            "source": "pytest",
        }

        survey_response = await client.post("/survey", json=survey_payload)

        assert survey_response.status_code == 200

        survey_response_data = survey_response.json()

        assert survey_response_data["status"] == "success"
        assert survey_response_data["message"] == (
            "Survey stored, latest_survey_id updated, and plan assigned"
        )

        created_survey_id = survey_response_data["survey_id"]
        created_plan_id = survey_response_data["plan_id"]

        assert ObjectId.is_valid(created_survey_id)
        assert ObjectId.is_valid(created_plan_id)

        # Step 3: Verify the survey exists in MongoDB.
        saved_survey = await surveys_collection.find_one(
            {"_id": ObjectId(created_survey_id)}
        )

        assert saved_survey is not None

        assert saved_survey["user_id"] == ObjectId(created_user_id)
        assert saved_survey["name"] == "Survey Test User"
        assert saved_survey["experience_level"] == "Intermediate"
        assert saved_survey["goal"] == "Build muscle"
        assert saved_survey["workout_duration_minutes"] == 60
        assert saved_survey["include_cardio"] is True
        assert saved_survey["workout_days_per_week"] == 4
        assert saved_survey["version"] == 1
        assert saved_survey["source"] == "pytest"

        assert "created_at" in saved_survey
        assert "updated_at" in saved_survey

        # Step 4: Verify users.latest_survey_id was updated.
        saved_user = await users_collection.find_one(
            {"_id": ObjectId(created_user_id)}
        )

        assert saved_user is not None
        assert saved_user["latest_survey_id"] == ObjectId(created_survey_id)

        # Step 5: Verify a user plan was created from the survey.
        saved_plan = await plans_collection.find_one(
            {"_id": ObjectId(created_plan_id)}
        )

        assert saved_plan is not None
        assert saved_plan["user_id"] == ObjectId(created_user_id)
        assert saved_plan["survey_id"] == ObjectId(created_survey_id)
        assert saved_plan["status"] == "active"

        # 4 days/week + cardio should map to this template.
        assert saved_plan["template_plan_id"] == "4day_push_pull_legs_cardio_alt"

        # Step 6: Verify users.active_plan_id was updated.
        saved_user_after_plan = await users_collection.find_one(
            {"_id": ObjectId(created_user_id)}
        )

        assert saved_user_after_plan is not None
        assert saved_user_after_plan["active_plan_id"] == ObjectId(created_plan_id)

    # Cleanup after test.
    if created_survey_id and ObjectId.is_valid(created_survey_id):
        await surveys_collection.delete_many({"_id": ObjectId(created_survey_id)})

    if created_plan_id and ObjectId.is_valid(created_plan_id):
        await plans_collection.delete_many({"_id": ObjectId(created_plan_id)})

    if created_user_id and ObjectId.is_valid(created_user_id):
        await users_collection.delete_many({"_id": ObjectId(created_user_id)})

    await users_collection.delete_many({"email": test_email})
