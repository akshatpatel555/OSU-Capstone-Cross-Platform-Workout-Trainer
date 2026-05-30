# tests/backend/completed_workout_saved.py

# test command:
# PYTHONPATH=. pytest tests/backend/completed_workout_saved.py -v | tee test_results/completed_workout_saved_results.txt


"""
Test: When a user completes a workout, the completed workout session is saved in MongoDB.

What this test verifies:
1. A user is created through /users/ensure.
2. The user submits a survey so they have an active workout plan.
3. Calling POST /workout/complete saves a workout session.
4. The saved workout session is linked to the correct user.
5. The saved workout session contains logged exercises and completed sets.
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
os.environ.setdefault("MONGODB_USER_WORKOUTS_COLLECTION", "user_workout_sessions")


@pytest.mark.asyncio
async def test_completed_workout_session_is_saved_in_mongodb():
    """
    Simulates a user completing a workout.

    Expected result:
    - API returns success.
    - A completed workout session document is inserted into user_workout_sessions.
    - The saved session belongs to the correct user.
    - The saved session contains workout metadata.
    - The saved session contains logged exercises and completed set data.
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
    workout_sessions_collection = db[
        os.getenv("MONGODB_USER_WORKOUTS_COLLECTION", "user_workout_sessions")
    ]

    unique_id = uuid.uuid4().hex[:8]
    test_email = f"completedworkout_{unique_id}@example.com"

    created_user_id = None
    created_session_id = None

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
            "display_name": "Completed Workout Test User",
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

        # Step 2: Submit a survey so the user has an active plan.
        survey_payload = {
            "user_id": created_user_id,
            "name": "Completed Workout Test User",
            "experience_level": "Intermediate",
            "goal": "Build muscle",
            "workout_duration_minutes": 60,
            "include_cardio": True,
            "workout_days_per_week": 4,
            "version": 1,
            "source": "pytest_completed_workout",
        }

        survey_response = await client.post("/survey", json=survey_payload)

        assert survey_response.status_code == 200

        survey_data = survey_response.json()
        assert survey_data["status"] == "success"

        plan_id = survey_data["plan_id"]
        assert ObjectId.is_valid(plan_id)

        # Step 3: Complete a workout.
        #
        # This payload mirrors the shape Flutter frontend sends:
        # {
        #   "user_id": "...",
        #   "workout": {
        #       "workout": {
        #           "workout_type": "...",
        #           "duration": 60,
        #           "logged_exercises": [...]
        #       },
        #       "program_day": 1,
        #       "can_skip": true
        #   }
        # }
        complete_payload = {
            "user_id": created_user_id,
            "workout": {
                "workout": {
                    "workout_type": "upper_body",
                    "duration": 60,
                    "logged_exercises": [
                        {
                            "exercise_id": "barbell_bench_press",
                            "name": "Barbell Bench Press",
                            "sets": [
                                {
                                    "set_number": 1,
                                    "weight": 135,
                                    "reps": 10,
                                    "is_completed": True,
                                },
                                {
                                    "set_number": 2,
                                    "weight": 135,
                                    "reps": 8,
                                    "is_completed": True,
                                },
                            ],
                        },
                        {
                            "exercise_id": "lat_pulldown",
                            "name": "Lat Pulldown",
                            "sets": [
                                {
                                    "set_number": 1,
                                    "weight": 100,
                                    "reps": 12,
                                    "is_completed": True,
                                }
                            ],
                        },
                    ],
                },
                "program_day": 1,
                "can_skip": True,
            },
        }

        complete_response = await client.post(
            "/workout/complete",
            json=complete_payload,
        )

        assert complete_response.status_code == 200

        complete_data = complete_response.json()

        assert complete_data["status"] == "success"

        created_session_id = (
            complete_data.get("session_id")
            or complete_data.get("workout_session_id")
            or complete_data.get("id")
        )

        assert created_session_id is not None
        assert ObjectId.is_valid(created_session_id)

        session_object_id = ObjectId(created_session_id)

        # Step 4: Verify the workout session exists in MongoDB.
        saved_session = await workout_sessions_collection.find_one(
            {"_id": session_object_id}
        )

        assert saved_session is not None

        # Step 5: Verify ownership and basic metadata.
        assert saved_session["user_id"] == user_object_id

        if saved_session.get("plan_instance_id") is not None:
            assert saved_session["plan_instance_id"] == ObjectId(plan_id)

        assert saved_session["workout_key"] == "upper_body"
        assert saved_session["workout_label"] is not None
        assert saved_session["duration_minutes"] == 60

        assert "date" in saved_session
        assert "created_at" in saved_session
        assert "updated_at" in saved_session

        # Step 6: Verify exercises were saved.
        assert "exercises" in saved_session
        assert isinstance(saved_session["exercises"], list)
        assert len(saved_session["exercises"]) == 2

        first_exercise = saved_session["exercises"][0]
        second_exercise = saved_session["exercises"][1]

        assert first_exercise["exercise_id"] == "barbell_bench_press"
        assert second_exercise["exercise_id"] == "lat_pulldown"

        assert "sets" in first_exercise
        assert isinstance(first_exercise["sets"], list)
        assert len(first_exercise["sets"]) == 2

        first_set = first_exercise["sets"][0]
        second_set = first_exercise["sets"][1]

        assert first_set["weight"] == 135
        assert first_set["reps"] == 10

        assert second_set["weight"] == 135
        assert second_set["reps"] == 8

        first_set_completed = first_set.get("completed")
        if first_set_completed is None:
            first_set_completed = first_set.get("is_completed")

        second_set_completed = second_set.get("completed")
        if second_set_completed is None:
            second_set_completed = second_set.get("is_completed")

        assert first_set_completed is True
        assert second_set_completed is True

        # Step 7: Verify the user's workout session count increased.
        user_session_count = await workout_sessions_collection.count_documents(
            {"user_id": user_object_id}
        )

        assert user_session_count == 1

    # Cleanup after test.
    if created_user_id and ObjectId.is_valid(created_user_id):
        user_object_id = ObjectId(created_user_id)

        await workout_sessions_collection.delete_many({"user_id": user_object_id})
        await surveys_collection.delete_many({"user_id": user_object_id})
        await plans_collection.delete_many({"user_id": user_object_id})
        await users_collection.delete_many({"_id": user_object_id})

    if created_session_id and ObjectId.is_valid(created_session_id):
        await workout_sessions_collection.delete_many(
            {"_id": ObjectId(created_session_id)}
        )

    await users_collection.delete_many({"email": test_email})
