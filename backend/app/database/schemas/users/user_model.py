# backend/app/database/schemas/users/user_model.py

"""
user_model.py

Pydantic models for the `users` MongoDB collection.

This module defines:
- Strongly-typed enums for controlled fields (auth provider, status, units, etc.)
- Nested sub-models for grouped user data (auth, profile, preferences)
- Request/response models used by the API (create, update, public)
- A MongoDB-friendly representation model (UserInDB) that supports `_id`
- Helpers for consistent timestamps and ObjectId handling

These models are designed to:
- Validate incoming API payloads
- Provide a consistent shape for documents stored in MongoDB
- Prevent "schema drift" by forbidding unexpected fields (`extra="forbid"`)
- Keep API responses JSON-friendly (ObjectId represented as a string)
"""
from __future__ import annotations
from datetime import datetime, timezone
from enum import Enum
from typing import Any, List, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator

try:
    from bson import ObjectId
except Exception:
    ObjectId = None

def now_utc() -> datetime:
    """
    Get the current UTC datetime
    """
    return datetime.now(timezone.utc)

class PyObjectId(str):
    """
    A JSON-friendly representation of MongoDB's ObjectId.

    MongoDB stores `_id` as an ObjectId type, which isn't JSON serializable by default.
    This helper type allows you to:
    - Accept either an actual bson.ObjectId or a valid ObjectId string
    - Normalize the value into a string for API responses and Pydantic models

    Where it's used:
    - `UserInDB.id` uses `PyObjectId` with alias `_id` so Mongo documents can be loaded
        directly into a Pydantic model.

    Notes:
    - If `bson` isn't installed/available, validation becomes less strict and accepts
        non-empty strings.
    """
    @classmethod
    def __get_validators__(cls):
        """
        Pydantic hook: yields validator functions used to validate/convert input values.

        Pydantic will call these validators when a field is typed as `PyObjectId`.
        """
        yield cls.validate

    @classmethod
    def validate(cls, value: Any, info: Any = None) -> str:
        """
        Validate and normalize ObjectId input.

        Supported inputs:
        - bson.ObjectId: converted to its string form
        - str: accepted only if it is a valid ObjectId string (when bson is available)

        Args:
            value (Any): Input value from MongoDB or an API payload.

        Returns:
            str: A validated ObjectId string.

        Raises:
            ValueError: If the value is None or not a valid ObjectId representation.
        """
        if value is None:
            raise ValueError("ObjectId cannot be None")

        if ObjectId is None:
            if isinstance(value, str) and len(value) > 0:
                return value
            raise ValueError("bson.ObjectId is not available and value is invalid")

        if isinstance(value, ObjectId):
            return str(value)

        if isinstance(value, str) and ObjectId.is_valid(value):
            return value

        raise ValueError(f"Invalid ObjectId: {value}")

class AuthProvider(str, Enum):
    """
    Supported authentication providers for user login.

    This is NOT survey-related.
    It describes how the user authenticates with your app.

    Examples:
    - "email": username/password (or email-based) login
    - "google": Google OAuth
    - "apple": Apple Sign-In
    """
    email = "email"
    google = "google"
    apple = "apple"

class UserStatus(str, Enum):
    """
    High-level account status.

    Used to quickly determine if the user should be allowed to use the app.

    Values:
    - active: normal account
    - disabled: account exists but login/use is blocked (admin action, policy, etc.)
    - deleted: soft-deleted account (kept for audit/history, not active in app)
    """
    active = "active"
    disabled = "disabled"
    deleted = "deleted"

class UnitSystem(str, Enum):
    """
    User's preferred measurement system.

    This drives how the UI displays measurements and how inputs are interpreted.

    Values:
    - imperial: pounds/inches style display
    - metric: kilograms/centimeters style display
    """
    imperial = "imperial"
    metric = "metric"

class ExperienceLevel(str, Enum):
    """
    User fitness experience level.

    This can appear in two places depending on your architecture:
    - Survey history (stored in `user_surveys`)
    - App-level defaults/current preference (stored in `users.preferences`)

    Here it is used as an optional preference default, not survey history.
    """
    beginner = "Beginner"
    intermediate = "Intermediate"
    advanced = "Advanced"

class AuthInfo(BaseModel):
    """
    Authentication metadata stored on the user document.

    This groups authentication-related fields so they stay organized and extensible.

    Fields:
        provider:
            Which auth provider the user uses (email/google/apple).
        provider_user_id:
            The provider's unique identifier for the user (common with OAuth).
            - For Google/Apple: usually the stable "sub" / subject identifier from tokens.
            - For email auth: can be None.

    model_config:
        extra="forbid" blocks unexpected keys to prevent schema drift.
    """
    provider: AuthProvider = AuthProvider.email
    provider_user_id: Optional[str] = None

    model_config = {"extra": "forbid"}

class UserProfile(BaseModel):
    """
    User's personal profile data.

    These are "about the person" fields, generally separate from:
    - authentication (`auth`)
    - app defaults (`preferences`)
    - survey submissions (`user_surveys`)

    Notes:
    - Measurements are stored in metric units (cm/kg) for consistency.
      The `units` field should be interpreted as the *display* preference.
    - `timezone` defaults to America/Los_Angeles for your current project needs.

    model_config:
        extra="forbid" blocks unexpected keys to prevent schema drift.
    """
    age: Optional[int] = Field(default=None, ge=0, le=120)
    sex: Optional[str] = None
    height_cm: Optional[float] = Field(default=None, ge=0)
    weight_kg: Optional[float] = Field(default=None, ge=0)

    units: UnitSystem = UnitSystem.imperial
    timezone: str = "America/Los_Angeles"

    model_config = {"extra": "forbid"}

class UserPreferences(BaseModel):
    """
    App-level default preferences (NOT survey history).

    Think of this as:
    - The user's baseline settings used when generating plans (if no survey yet)
    - Convenience defaults so the user doesn't need to re-enter info repeatedly

    Examples:
    - Default workout days per week
    - Whether they generally want cardio included
    - A default experience level used for plan generation logic

    Survey answers should be stored in the `user_surveys` collection so you keep history.

    model_config:
        extra="forbid" blocks unexpected keys to prevent schema drift.
    """
    weekly_workout_days_default: Optional[int] = Field(default=None, ge=1, le=7)
    include_cardio_default: Optional[bool] = None
    experience_level_default: Optional[ExperienceLevel] = None

    model_config = {"extra": "forbid"}



class UserBase(BaseModel):
    """
    Core user fields shared across multiple user models.

    This base model is used to compose:
    - UserCreate (request payload)
    - UserInDB (database document representation)

    It contains:
    - Identity fields (email, display name, avatar)
    - Nested grouped objects (auth, profile, preferences)
    - Account metadata (status, roles)

    Important behavior:
    - `normalize_email` forces email storage in lowercase for consistent lookups
        and to support a unique index on email without case-sensitivity surprises.
    - `extra="forbid"` ensures you only store fields you explicitly support.
    """
    email: EmailStr
    display_name: Optional[str] = None
    avatar_url: Optional[str] = None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> EmailStr:
        """
        Normalize email to lowercase before storing/using it.

        Why:
        - Prevent duplicates like "User@x.com" vs "user@x.com"
        - Make lookups predictable (`get_user_by_email`)
        - Works cleanly with a unique MongoDB index on `email`

        Args:
            value (EmailStr): Email validated by Pydantic.

        Returns:
            EmailStr: Lowercased email.
        """
        return str(value).lower()

    auth: AuthInfo = Field(default_factory=AuthInfo)
    profile: UserProfile = Field(default_factory=UserProfile)
    preferences: UserPreferences = Field(default_factory=UserPreferences)

    status: UserStatus = UserStatus.active
    roles: List[str] = Field(default_factory=lambda: ["user"])

    model_config = {"extra": "forbid"}

class UserCreate(UserBase):
    """
    Request model for creating a new user.

    Right now, it inherits all fields from UserBase and doesn't add anything,
    but keeping this class is still useful because:
    - Your API can clearly distinguish create payloads from update payloads
    - You can add create-only fields later (e.g., accept_terms, referral_code)
    - You can apply create-specific validation later without affecting UserBase
    """
    pass

class UserUpdate(BaseModel):
    """
    Request model for PATCH updates to a user.

    Every field is optional so clients can send partial updates.

    Important note about nested objects:
    - This model allows `profile` and `preferences` to be partially provided.
    - Your repository layer should update nested fields using dot-notation
        so you don't overwrite the entire `profile`/`preferences` object.

    model_config:
        extra="forbid" blocks unexpected keys to prevent schema drift.
    """
    display_name: Optional[str] = None
    avatar_url: Optional[str] = None

    profile: Optional[UserProfile] = None
    preferences: Optional[UserPreferences] = None

    status: Optional[UserStatus] = None
    roles: Optional[List[str]] = None

    model_config = {"extra": "forbid"}

class UserInDB(UserBase):
    """
    Representation of a user document as stored in MongoDB.

    Differences from UserBase:
    - Adds `id` which maps to MongoDB's `_id` field via alias.
    - Adds references to other collections:
        - latest_survey_id: points to the latest survey submission for this user
        - active_plan_id: points to the user's active plan instance
    - Adds auditing timestamps:
        - created_at / updated_at
        - last_login_at

    Notes:
    - Mongo stores `_id` as ObjectId, but `id` is represented as `PyObjectId` (string)
        for JSON compatibility.
    - `populate_by_name=True` allows constructing this model from Mongo documents
        that use `_id` instead of `id`.
    """
    id: PyObjectId = Field(alias="_id")

    latest_survey_id: Optional[PyObjectId] = None
    active_plan_id: Optional[PyObjectId] = None

    created_at: datetime = Field(default_factory=now_utc)
    updated_at: datetime = Field(default_factory=now_utc)
    last_login_at: Optional[datetime] = None

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "extra": "forbid",
        "json_encoders": {
            datetime: lambda dt: dt.isoformat(),
        },
    }

class UserPublic(BaseModel):
    """
    Public-facing user model returned to the client.

    This model intentionally excludes sensitive/internal fields like:
    - auth.provider_user_id (OAuth subject identifiers)
    - any future password hashes or security-related fields

    It includes:
    - basic identity info
    - profile/preferences (safe for client usage)
    - status/roles (useful for UI gating / admin UI)
    - references (latest_survey_id, active_plan_id) as strings
    - timestamps

    Use `from_db` to convert a `UserInDB` (Mongo representation) to this safe shape.
    """
    id: str
    email: EmailStr
    display_name: Optional[str] = None
    avatar_url: Optional[str] = None

    profile: UserProfile
    preferences: UserPreferences

    status: UserStatus
    roles: List[str]

    latest_survey_id: Optional[str] = None
    active_plan_id: Optional[str] = None

    created_at: datetime
    updated_at: datetime
    last_login_at: Optional[datetime] = None

    model_config = {"extra": "forbid"}

    @classmethod
    def from_db(cls, user: UserInDB) -> "UserPublic":
        """
        Convert a database user model (UserInDB) into a safe public response (UserPublic).

        This method:
        - Ensures ObjectId-like fields are serialized as strings
        - Drops authentication internals (by only mapping allowed fields)
        - Produces a payload suitable for returning from API endpoints

        Args:
            user (UserInDB): User document loaded from MongoDB.

        Returns:
            UserPublic: Sanitized user object safe for API responses.
        """
        return cls(
            id=str(user.id),
            email=user.email,
            display_name=user.display_name,
            avatar_url=user.avatar_url,
            profile=user.profile,
            preferences=user.preferences,
            status=user.status,
            roles=user.roles,
            latest_survey_id=str(user.latest_survey_id) if user.latest_survey_id else None,
            active_plan_id=str(user.active_plan_id) if user.active_plan_id else None,
            created_at=user.created_at,
            updated_at=user.updated_at,
            last_login_at=user.last_login_at,
        )
