# backend/app/services/plan_assignment.py

"""
backend/app/services/plan_assignment.py

Service logic for assigning a workout plan template to a user based on their
latest survey answers.

V1 Scope (by design):
- Only uses:
    - workout_days_per_week
    - include_cardio
- Does NOT use:
    - goal, experience_level, workout_duration_minutes, etc.
  (Those will be used later when building actual workouts/exercise selection.)

What this service does:
1) Read user's latest survey from `user_surveys`
2) Choose a workout template id (`template_plan_id`)
3) Optionally deactivate any existing active plan
4) Create a new `user_plans` document
5) Update `users.active_plan_id` to point at the newly created plan
"""

from __future__ import annotations

import os

from dotenv import load_dotenv
from pymongo import ReturnDocument

from backend.app.database.client import get_db
from backend.app.database.schemas.users.user_model import now_utc
from backend.app.database.schemas.user_surveys import get_latest_user_survey_for_user
from backend.app.database.schemas.user_plans import (
    PlanStatus,
    UserPlanCreate,
    UserPlanInDB,
    create_user_plan,
    get_active_user_plan_for_user,
    update_user_plan,
)
from backend.app.database.schemas.user_plans.user_plan_model import UserPlanUpdate
from backend.app.database.schemas.users.users_collection import convert_to_object_id

load_dotenv(dotenv_path="backend/.env")

USERS_COLLECTION_NAME = os.getenv("MONGODB_USERS_COLLECTION", "users")


class PlanAssignmentError(Exception):
    """
    Raised when plan assignment cannot be completed (missing survey, invalid data, etc.)
    """


def select_template_plan_id(*, workout_days_per_week: int, include_cardio: bool) -> str:
    """
    Map the survey's (days/week, include_cardio) to a template workout_plan_id.

    This mapping is based on the templates currently defined in:
    backend/app/database/schemas/workout_templates/workout_plans.py

    Args:
        workout_days_per_week: Desired training days per week (2..6).
        include_cardio: Whether the user wants cardio included.

    Returns:
        The template workout_plan_id string.

    Raises:
        ValueError: If workout_days_per_week is outside 2..6.
    """
    if workout_days_per_week not in (2, 3, 4, 5, 6):
        raise ValueError("workout_days_per_week must be one of: 2, 3, 4, 5, 6")

    mapping = {
        (2, False): "2day_upper_lower",
        (2, True): "2day_full_body_cardio",
        (3, False): "3day_push_pull_legs",
        (3, True): "3day_upper_cardio_lower",
        (4, False): "4day_upper_lower_split",
        (4, True): "4day_push_pull_legs_cardio_alt",
        (5, False): "5day_push_pull_legs",
        (5, True): "5day_upper_lower_cardio",
        (6, False): "6day_push_pull_legs",
        (6, True): "6day_push_pull_legs_cardio_upper_lower",
    }

    return mapping[(workout_days_per_week, include_cardio)]


async def assign_plan_for_user_from_latest_survey(
    *,
    user_id: str,
    deactivate_existing_active_plan: bool = True,
    existing_plan_new_status: PlanStatus = PlanStatus.abandoned,
) -> UserPlanInDB:
    """
    Assign a workout plan to the user based on their latest survey.

    Steps:
    1) Fetch latest survey for user.
    2) Determine template_plan_id using ONLY:
        - workout_days_per_week
        - include_cardio
    3) Optionally deactivate an existing active plan so only one is active.
    4) Create a new UserPlan document (status=active).
    5) Update users.active_plan_id to the new plan id.

    Args:
        user_id: MongoDB user _id as a string.
        deactivate_existing_active_plan: If True, any currently active plan is updated.
        existing_plan_new_status: Status to set on the old active plan if deactivated.

    Returns:
        The newly created UserPlanInDB.

    Raises:
        PlanAssignmentError: If the user has no survey or update fails.
    """
    latest_survey = await get_latest_user_survey_for_user(user_id)
    if not latest_survey:
        raise PlanAssignmentError(
            f"Cannot assign plan: user_id={user_id} has no survey submissions."
        )

    template_plan_id = select_template_plan_id(
        workout_days_per_week=latest_survey.workout_days_per_week,
        include_cardio=latest_survey.include_cardio,
    )

    # Enforce single active plan per user
    if deactivate_existing_active_plan:
        existing_active = await get_active_user_plan_for_user(user_id)
        if existing_active:
            await update_user_plan(
                str(existing_active.id),
                UserPlanUpdate(status=existing_plan_new_status),
            )

    # Create the new plan instance.
    new_plan = await create_user_plan(
        UserPlanCreate(
            user_id=user_id,
            survey_id=str(latest_survey.id),
            template_plan_id=template_plan_id,
            status=PlanStatus.active,
            start_date=now_utc(),
            current_week=1,
            current_day=1,
        )
    )

    # Update users.active_plan_id to point at this new plan.
    users_collection = get_db()[USERS_COLLECTION_NAME]
    user_object_id = convert_to_object_id(user_id)
    current_time = now_utc()

    updated_user = await users_collection.find_one_and_update(
        {"_id": user_object_id},
        {
            "$set": {
                "active_plan_id": convert_to_object_id(str(new_plan.id)),
                "updated_at": current_time,
            }
        },
        return_document=ReturnDocument.AFTER,
    )
    if not updated_user:
        plans_collection = get_db()[os.getenv("MONGODB_USER_PLANS_COLLECTION", "user_plans")]
        await plans_collection.delete_one({"_id": convert_to_object_id(str(new_plan.id))})
        raise PlanAssignmentError(f"Failed to update users.active_plan_id for user_id={user_id}")

    return new_plan


async def preview_template_plan_id_for_user(*, user_id: str) -> str:
    """
    Helper for debugging/UI preview: returns the template_plan_id that WOULD be assigned,
    without creating a user plan or updating the user document.
    """
    latest_survey = await get_latest_user_survey_for_user(user_id)
    if not latest_survey:
        raise PlanAssignmentError(f"No latest survey found for user_id={user_id}")

    return select_template_plan_id(
        workout_days_per_week=latest_survey.workout_days_per_week,
        include_cardio=latest_survey.include_cardio,
    )
