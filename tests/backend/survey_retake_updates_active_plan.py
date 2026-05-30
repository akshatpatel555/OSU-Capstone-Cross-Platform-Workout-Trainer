# tests/backend/survey_retake_updates_active_plan.py

# test command:
# PYTHONPATH=. pytest tests/backend/survey_retake_updates_active_plan.py -v | tee test_results/survey_retake_updates_active_plan_results.txt


"""
Test: Retaking the survey updates the active workout plan based on the newest answers.

What this test verifies:
1. A user is created through /users/ensure.
2. The user submits an initial survey.
3. The initial survey creates an active plan based on the first survey answers.
4. The user retakes the survey with different workout preferences.
5. The retake creates or assigns a new active plan based on the newest answers.
6. users.active_plan_id points to the newest plan.
7. The newest plan's template_plan_id matches the retake survey answers.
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
async def test_survey_retake_updates_active_plan_from_newest_answers():
    """
    Simulates a user changing their survey answers.

    Expected result:
    - First survey creates a plan for the first preferences.
    - Retake survey creates a plan for the new preferences.
    - users.active_plan_id updates to the newest plan.
    - The newest active plan matches the newest survey answers.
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
    test_email = f"retakeactiveplan_{unique_id}@example.com"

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
            "display_name": "Retake Active Plan Test User",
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

        # Step 2: Submit first survey.
        # 2 days/week + no cardio should map to 2day_upper_lower.
        first_survey_payload = {
            "user_id": created_user_id,
            "name": "Retake Active Plan Test User",
            "experience_level": "Beginner",
            "goal": "Build muscle",
            "workout_duration_minutes": 60,
            "include_cardio": False,
            "workout_days_per_week": 2,
            "version": 1,
            "source": "pytest_initial_active_plan",
        }

        first_response = await client.post("/survey", json=first_survey_payload)

        assert first_response.status_code == 200

        first_data = first_response.json()
        assert first_data["status"] == "success"

        first_survey_id = first_data["survey_id"]
        first_plan_id = first_data["plan_id"]

        assert ObjectId.is_valid(first_survey_id)
        assert ObjectId.is_valid(first_plan_id)

        first_plan_object_id = ObjectId(first_plan_id)

        first_plan = await plans_collection.find_one(
            {"_id": first_plan_object_id}
        )

        assert first_plan is not None
        assert first_plan["user_id"] == user_object_id
        assert first_plan["survey_id"] == ObjectId(first_survey_id)
        assert first_plan["status"] == "active"
        assert first_plan["template_plan_id"] == "2day_upper_lower"

        user_after_first_survey = await users_collection.find_one(
            {"_id": user_object_id}
        )

        assert user_after_first_survey is not None
        assert user_after_first_survey["active_plan_id"] == first_plan_object_id

        # Step 3: Retake survey with different preferences.
        # 6 days/week + cardio should map to 6day_push_pull_legs_cardio_upper_lower.
        second_survey_payload = {
            "user_id": created_user_id,
            "name": "Retake Active Plan Test User",
            "experience_level": "Advanced",
            "goal": "Lose weight",
            "workout_duration_minutes": 90,
            "include_cardio": True,
            "workout_days_per_week": 6,
            "version": 1,
            "source": "pytest_retake_active_plan",
        }

        second_response = await client.post("/survey", json=second_survey_payload)

        assert second_response.status_code == 200

        second_data = second_response.json()
        assert second_data["status"] == "success"

        second_survey_id = second_data["survey_id"]
        second_plan_id = second_data["plan_id"]

        assert ObjectId.is_valid(second_survey_id)
        assert ObjectId.is_valid(second_plan_id)

        second_plan_object_id = ObjectId(second_plan_id)

        # Step 4: Verify the second/newest plan was created from retake answers.
        second_plan = await plans_collection.find_one(
            {"_id": second_plan_object_id}
        )

        assert second_plan is not None
        assert second_plan["user_id"] == user_object_id
        assert second_plan["survey_id"] == ObjectId(second_survey_id)
        assert second_plan["status"] == "active"

        # This is the main assertion for this test:
        # The active plan should match the newest survey answers.
        assert (
            second_plan["template_plan_id"]
            == "6day_push_pull_legs_cardio_upper_lower"
        )

        # Step 5: Verify users.active_plan_id points to the newest plan.
        user_after_retake = await users_collection.find_one(
            {"_id": user_object_id}
        )

        assert user_after_retake is not None
        assert user_after_retake["active_plan_id"] == second_plan_object_id
        assert user_after_retake["active_plan_id"] != first_plan_object_id

        # Step 6: Verify users.latest_survey_id also points to the newest survey.
        assert user_after_retake["latest_survey_id"] == ObjectId(second_survey_id)
        assert user_after_retake["latest_survey_id"] != ObjectId(first_survey_id)

        # Step 7: Verify the first plan still exists, but is no longer the active reference.
        first_plan_still_exists = await plans_collection.find_one(
            {"_id": first_plan_object_id}
        )

        assert first_plan_still_exists is not None
        assert first_plan_still_exists["template_plan_id"] == "2day_upper_lower"

        # Step 8: Verify the user has at least two plan records.
        plan_count = await plans_collection.count_documents(
            {"user_id": user_object_id}
        )

        assert plan_count >= 2

    # Cleanup after test.
    if created_user_id and ObjectId.is_valid(created_user_id):
        user_object_id = ObjectId(created_user_id)

        await surveys_collection.delete_many({"user_id": user_object_id})
        await plans_collection.delete_many({"user_id": user_object_id})
        await users_collection.delete_many({"_id": user_object_id})

    await users_collection.delete_many({"email": test_email})
