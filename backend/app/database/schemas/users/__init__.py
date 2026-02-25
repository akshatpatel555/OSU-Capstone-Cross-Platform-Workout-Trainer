# backend/app/database/schemas/users/__init__.py

# Models
from .user_model import (
    PyObjectId,
    AuthProvider,
    UserStatus,
    UnitSystem,
    ExperienceLevel,
    AuthInfo,
    UserProfile,
    UserPreferences,
    UserBase,
    UserCreate,
    UserUpdate,
    UserInDB,
    UserPublic,
    now_utc,
)

# Functions
from .users_collection import (
    ensure_user_indexes,
    create_user,
    get_user_by_id,
    get_user_by_email,
    update_user,
    set_last_login,
    soft_delete_user,
    hard_delete_user,
)

__all__ = [
    # Models / helpers
    "PyObjectId",
    "AuthProvider",
    "UserStatus",
    "UnitSystem",
    "ExperienceLevel",
    "AuthInfo",
    "UserProfile",
    "UserPreferences",
    "UserBase",
    "UserCreate",
    "UserUpdate",
    "UserInDB",
    "UserPublic",
    "now_utc",
    # Functions
    "ensure_user_indexes",
    "create_user",
    "get_user_by_id",
    "get_user_by_email",
    "update_user",
    "set_last_login",
    "soft_delete_user",
    "hard_delete_user",
]
