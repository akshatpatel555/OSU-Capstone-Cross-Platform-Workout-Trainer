# backend/app/database/schemas/user_plans/__init__.py

"""
User plans schema package.

Exports:
- Pydantic models for the `user_plans` collection
- Async collection helpers (indexes + CRUD)
- MongoDB JSON Schema validation apply function
"""

# Models / enums
from .user_plan_model import (
    PlanStatus,
    PlanSwap,
    PlanProgress,
    PlanOverrides,
    UserPlanBase,
    UserPlanCreate,
    UserPlanUpdate,
    UserPlanInDB,
    UserPlanPublic,
)

# Collection helpers
from .user_plan_collection import (
    ensure_user_plan_indexes,
    create_user_plan,
    get_user_plan_by_id,
    list_user_plans_for_user,
    get_active_user_plan_for_user,
    update_user_plan,
    delete_user_plan,
)

# Schema validation
from .user_plan_schema import apply_user_plan_schema_validation

__all__ = [
    # Models / enums
    "PlanStatus",
    "PlanSwap",
    "PlanProgress",
    "PlanOverrides",
    "UserPlanBase",
    "UserPlanCreate",
    "UserPlanUpdate",
    "UserPlanInDB",
    "UserPlanPublic",
    # Collection helpers
    "ensure_user_plan_indexes",
    "create_user_plan",
    "get_user_plan_by_id",
    "list_user_plans_for_user",
    "get_active_user_plan_for_user",
    "update_user_plan",
    "delete_user_plan",
    # Schema validation
    "apply_user_plan_schema_validation",
]
