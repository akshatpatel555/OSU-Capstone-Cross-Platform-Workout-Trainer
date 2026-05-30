# tests/backend/dashboard_stats_from_mongodb.py

# test command:
# PYTHONPATH=. pytest tests/backend/dashboard_stats_from_mongodb.py -v | tee test_results/dashboard_stats_from_mongodb_results.txt


"""
Test: Dashboard displays information based on the correct data stored in MongoDB.
What this test verifies:
1. A user is created through /users/ensure.
2. Completed workout sessions are inserted into user_workout_sessions.
3. GET /workout/dashboard-stats/{user_id} returns dashboard values based on MongoDB.
4. The returned workout count, total minutes, and current streak are correct.
"""

import os
import uuid
from datetime import datetime, timezone, timedelta

import pytest
from bson import ObjectId
from httpx import AsyncClient, ASGITransport


# Use a separate test database so this test does not touch normal app data.
os.environ.setdefault("MONGODB_DB", "trainer_app_test")
os.environ.setdefault("MONGODB_USERS_COLLECTION", "users")
os.environ.setdefault("MONGODB_USER_WORKOUTS_COLLECTION", "user_workout_sessions")


@pytest.mark.asyncio
async def test_dashboard_stats_are_calculated_from_mongodb_workout_sessions():
    """
    Simulates the dashboard loading stats from MongoDB.
    Expected result:
    - workouts_completed equals the number of saved workout sessions.
    - total_minutes_worked_out equals the sum of duration_minutes.
    - current_streak counts consecutive workout days correctly.
    """

    # Import after setting environment variables so the app uses the test DB.
    from backend.app.main import app
    from backend.app.database.client import get_db

    db = get_db()

    users_collection = db[os.getenv("MONGODB_USERS_COLLECTION", "users")]
    workout_sessions_collection = db[
        os.getenv("MONGODB_USER_WORKOUTS_COLLECTION", "user_workout_sessions")
    ]

    unique_id = uuid.uuid4().hex[:8]
    test_email = f"dashboardstats_{unique_id}@example.com"

    created_user_id = None

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        # Step 1: Create a test user.
        ensure_payload = {
            "email": test_email,
            "provider": "email",
            "provider_user_id": None,
            "display_name": "Dashboard Stats Test User",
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

        # Step 2: Insert completed workout sessions directly into MongoDB.
        #
        # We create:
        # - one workout today
        # - one workout yesterday
        # - one workout three days ago
        #
        # - workouts_completed = 3
        # - total_minutes_worked_out = 45 + 60 + 30 = 135
        # - current_streak = 2 because today and yesterday are consecutive,
        #   but three days ago is separated by a missing day.
        now = datetime.now(timezone.utc)
        today = now
        yesterday = now - timedelta(days=1)
        three_days_ago = now - timedelta(days=3)

        session_documents = [
            {
                "user_id": user_object_id,
                "plan_instance_id": None,
                "date": today,
                "workout_key": "upper_body",
                "workout_label": "Upper Body",
                "duration_minutes": 45,
                "notes": "Dashboard stats test session today.",
                "exercises": [],
                "totals": None,
                "created_at": now,
                "updated_at": now,
            },
            {
                "user_id": user_object_id,
                "plan_instance_id": None,
                "date": yesterday,
                "workout_key": "legs",
                "workout_label": "Legs",
                "duration_minutes": 60,
                "notes": "Dashboard stats test session yesterday.",
                "exercises": [],
                "totals": None,
                "created_at": now,
                "updated_at": now,
            },
            {
                "user_id": user_object_id,
                "plan_instance_id": None,
                "date": three_days_ago,
                "workout_key": "push",
                "workout_label": "Push",
                "duration_minutes": 30,
                "notes": "Dashboard stats test session three days ago.",
                "exercises": [],
                "totals": None,
                "created_at": now,
                "updated_at": now,
            },
        ]

        insert_result = await workout_sessions_collection.insert_many(
            session_documents
        )

        assert len(insert_result.inserted_ids) == 3

        # Step 3: Call the dashboard stats endpoint.
        dashboard_response = await client.get(
            f"/workout/dashboard-stats/{created_user_id}"
        )

        assert dashboard_response.status_code == 200

        dashboard_data = dashboard_response.json()

        assert dashboard_data["status"] == "success"
        assert "dashboard_stats" in dashboard_data

        stats = dashboard_data["dashboard_stats"]

        # Step 4: Verify dashboard stats match MongoDB data.
        assert stats["workouts_completed"] == 3
        assert stats["total_minutes_worked_out"] == 135
        assert stats["current_streak"] == 2

        # Step 5: Double-check MongoDB really has the source records.
        saved_session_count = await workout_sessions_collection.count_documents(
            {"user_id": user_object_id}
        )

        assert saved_session_count == 3

    # Cleanup after test.
    if created_user_id and ObjectId.is_valid(created_user_id):
        user_object_id = ObjectId(created_user_id)

        await workout_sessions_collection.delete_many({"user_id": user_object_id})
        await users_collection.delete_many({"_id": user_object_id})

    await users_collection.delete_many({"email": test_email})
