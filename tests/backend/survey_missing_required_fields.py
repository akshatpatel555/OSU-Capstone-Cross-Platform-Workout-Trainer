# tests/backend/survey_missing_required_fields.py

# test command:
# PYTHONPATH=. pytest tests/backend/survey_missing_required_fields.py -v | tee test_results/survey_missing_required_fields_results.txt


"""
Test: Backend and database properly handle survey submissions with missing required fields.

What this test verifies:
1. A valid user is created through /users/ensure.
2. Submitting an incomplete survey payload is rejected.
3. No invalid survey document is inserted into user_surveys.
4. users.latest_survey_id remains None.
5. No user_plans document is created from the invalid survey.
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
async def test_survey_submission_with_missing_required_fields_is_rejected():
    """
    Simulates submitting an incomplete survey.

    Expected result:
    - API returns a validation/client error.
    - No survey is inserted.
    - User latest_survey_id is not updated.
    - No active plan is created.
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
    test_email = f"missingsurveyfields_{unique_id}@example.com"

    created_user_id = None

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        # Step 1: Create a valid user first.
        ensure_payload = {
            "email": test_email,
            "provider": "email",
            "provider_user_id": None,
            "display_name": "Missing Survey Fields Test User",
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

        # Verify the user starts with no latest survey or active plan.
        user_before_invalid_survey = await users_collection.find_one(
            {"_id": user_object_id}
        )

        assert user_before_invalid_survey is not None
        assert user_before_invalid_survey.get("latest_survey_id") is None
        assert user_before_invalid_survey.get("active_plan_id") is None

        # Step 2: Submit an invalid survey.
        #
        # Missing required fields:
        # - name
        # - goal
        # - workout_duration_minutes
        # - include_cardio
        # - workout_days_per_week
        invalid_survey_payload = {
            "user_id": created_user_id,
            "experience_level": "Beginner",
            "version": 1,
            "source": "pytest_missing_required_fields",
        }

        invalid_survey_response = await client.post(
            "/survey",
            json=invalid_survey_payload,
        )

        assert invalid_survey_response.status_code in (400, 422)

        # Step 3: Verify no survey document was saved for this user.
        survey_count = await surveys_collection.count_documents(
            {"user_id": user_object_id}
        )

        assert survey_count == 0

        invalid_source_survey_count = await surveys_collection.count_documents(
            {"source": "pytest_missing_required_fields"}
        )

        assert invalid_source_survey_count == 0

        # Step 4: Verify the user document was not updated with latest_survey_id.
        user_after_invalid_survey = await users_collection.find_one(
            {"_id": user_object_id}
        )

        assert user_after_invalid_survey is not None
        assert user_after_invalid_survey.get("latest_survey_id") is None

        # Step 5: Verify no plan was created from the invalid survey.
        plan_count = await plans_collection.count_documents(
            {"user_id": user_object_id}
        )

        assert plan_count == 0

        assert user_after_invalid_survey.get("active_plan_id") is None

    # Cleanup after test.
    if created_user_id and ObjectId.is_valid(created_user_id):
        user_object_id = ObjectId(created_user_id)

        await surveys_collection.delete_many({"user_id": user_object_id})
        await plans_collection.delete_many({"user_id": user_object_id})
        await users_collection.delete_many({"_id": user_object_id})

    await surveys_collection.delete_many({"source": "pytest_missing_required_fields"})
    await users_collection.delete_many({"email": test_email})
