# backend/app/main.py
from typing import Optional
from fastapi import FastAPI, HTTPException, status, Body
from fastapi.middleware.cors import CORSMiddleware
from bson import ObjectId
from fastapi import HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr
from backend.database import db
from .models import LoginRequest, LoginResponse, Workout, WorkoutCreate
from .data import list_workouts, add_workout
from .generator.generator import generate_workout

app = FastAPI(title="Personal Trainer Demo API", version="0.1.0")

# allow Flutter during dev (we can tighten later)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class EnsureUserRequest(BaseModel):
    email: EmailStr
    provider: str = "email"  # "email" | "google" | "apple"
    provider_user_id: Optional[str] = None
    display_name: Optional[str] = None
    timezone: str = "America/Los_Angeles"
    units: str = "imperial"

@app.post("/users/ensure")
async def ensure_user(payload: EnsureUserRequest):
    """
    Idempotent: create the user in Mongo if they don't exist yet; otherwise return existing.
    Uses email as the primary lookup key (lowercased).
    """
    email = str(payload.email).lower()

    # 1) Preferred path: use your schemas/repo functions if available
    try:
        from backend.app.database.schemas.users import (
            get_user_by_email,
            create_user,
            UserCreate,
            UserPublic,
        )

        existing = await get_user_by_email(email)
        if existing:
            return {"status": "success", "user": UserPublic.from_db(existing).model_dump()}

        # Create with defaults that match your schema
        new_user = await create_user(
            UserCreate(
                email=email,
                display_name=payload.display_name,
                auth={
                    "provider": payload.provider,
                    "provider_user_id": payload.provider_user_id,
                },
                profile={
                    "units": payload.units,
                    "timezone": payload.timezone,
                },
                preferences={},
                status="active",
                roles=["user"],
            )
        )

        return {"status": "success", "user": UserPublic.from_db(new_user).model_dump()}

    except Exception as schema_path_error:
        # 2) Fallback path: write directly using your existing db handle (Motor)
        print(f"[USERS ENSURE] schema path not used: {type(schema_path_error).__name__}: {schema_path_error}")

        import os
        from datetime import datetime, timezone

        USERS_COLLECTION_NAME = os.getenv("MONGODB_USERS_COLLECTION", "users")
        users_collection = db[USERS_COLLECTION_NAME] if hasattr(db, "__getitem__") else db.users

        existing = await users_collection.find_one({"email": email})
        if existing:
            existing["_id"] = str(existing["_id"])
            # Convert pointers if they exist
            if "latest_survey_id" in existing and existing["latest_survey_id"] is not None:
                existing["latest_survey_id"] = str(existing["latest_survey_id"])
            if "active_plan_id" in existing and existing["active_plan_id"] is not None:
                existing["active_plan_id"] = str(existing["active_plan_id"])
            return {"status": "success", "user": existing}

        now = datetime.now(timezone.utc)
        doc = {
            "email": email,
            "display_name": payload.display_name,
            "auth": {"provider": payload.provider, "provider_user_id": payload.provider_user_id},
            "preferences": {},
            "profile": {"units": payload.units, "timezone": payload.timezone},
            "roles": ["user"],
            "status": "active",
            "created_at": now,
            "updated_at": now,
            "latest_survey_id": None,
            "active_plan_id": None,
        }

        result = await users_collection.insert_one(doc)
        doc["_id"] = str(result.inserted_id)
        return {"status": "success", "user": doc}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest):
    if not payload.email or not payload.password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing credentials")
    return LoginResponse(access_token="demo-token-123")

@app.get("/workouts", response_model=list[Workout])
def get_workouts():
    return list_workouts()

@app.post("/workouts", response_model=Workout, status_code=status.HTTP_201_CREATED)
def create_workout(payload: WorkoutCreate):
    if payload.intensity not in {"low", "medium", "high"}:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid intensity")
    return add_workout(payload.title, payload.minutes, payload.intensity)

# ---------------------------------------------
# New route from Luke (Survey submission)
# ---------------------------------------------
@app.post("/survey")
async def receive_survey(raw: dict = Body(...)):
    """
    Receives survey data from Flutter and returns clean JSON.
    """
    print(f"[SURVEY DEBUG] raw body: {raw}")

    days_per_week = int(raw.get("days_per_week", 0))
    include_cardio = bool(raw.get("include_cardio", False))

    # Return plain dictionary, not stringified JSON
    payload = {
        "status": "success",
        "message": "Survey received",
        "data": {
            "days_per_week": days_per_week,
            "include_cardio": include_cardio
        }
    }

    return JSONResponse(content=payload)


# ---------------------------------------------
# New route from Jackson (Survey submission)
# ---------------------------------------------

# @app.post("/survey")
# async def receive_survey(raw: dict = Body(...)):
#     """
#     Receives survey data from Flutter.

#     NEW behavior:
#     - Stores the survey to Mongo (user_surveys when available; otherwise falls back to db.surveys)
#     - Updates user's latest_survey_id (when schemas are available)
#     - Assigns/updates the user's plan using plan_assignment service (when available)

#     Backwards compatible:
#     - Accepts older keys: days_per_week/include_cardio
#     - Accepts new keys: workout_days_per_week/include_cardio + other new fields
#     """
#     print(f"[SURVEY] raw body: {raw}")

#     # -----------------------------
#     # Normalize payload (support both old + new keys)
#     # -----------------------------
#     user_id = raw.get("user_id")

#     # Old: days_per_week; New: workout_days_per_week
#     workout_days_per_week = raw.get("workout_days_per_week", raw.get("days_per_week"))
#     include_cardio = raw.get("include_cardio", raw.get("includeCardio"))

#     # New survey fields
#     name = raw.get("name")
#     experience_level = raw.get("experience_level", raw.get("experienceLevel"))
#     goal = raw.get("goal")
#     workout_duration_minutes = raw.get("workout_duration_minutes", raw.get("workoutDurationMinutes"))

#     # Basic validation
#     if not user_id:
#         raise HTTPException(
#             status_code=status.HTTP_400_BAD_REQUEST,
#             detail="user_id is required (Mongo ObjectId string).",
#         )

#     if workout_days_per_week is None:
#         raise HTTPException(
#             status_code=status.HTTP_400_BAD_REQUEST,
#             detail="workout_days_per_week is required.",
#         )

#     if include_cardio is None:
#         raise HTTPException(
#             status_code=status.HTTP_400_BAD_REQUEST,
#             detail="include_cardio is required.",
#         )

#     try:
#         workout_days_per_week = int(workout_days_per_week)
#     except Exception:
#         raise HTTPException(
#             status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
#             detail="workout_days_per_week must be an int.",
#         )

#     # NOTE: if frontend ever sends "true"/"false" strings, bool("false") == True.
#     # This keeps current behavior but normalizes common string forms too.
#     if isinstance(include_cardio, str):
#         include_cardio = include_cardio.strip().lower() in ("1", "true", "yes", "y", "t")
#     else:
#         include_cardio = bool(include_cardio)

#     normalized = {
#         "user_id": user_id,
#         "name": name,
#         "experience_level": experience_level,
#         "goal": goal,
#         "workout_duration_minutes": workout_duration_minutes,
#         "workout_days_per_week": workout_days_per_week,
#         "include_cardio": include_cardio,
#         "raw": raw,  # keep raw for debugging during dev
#     }

#     # -----------------------------
#     # Preferred path: use your schemas + plan_assignment service
#     # -----------------------------
#     try:
#         from backend.app.services.plan_assignment import assign_plan_for_user_from_latest_survey

#         from backend.app.database.schemas.user_surveys import create_user_survey
#         from backend.app.database.schemas.user_surveys.user_survey_model import UserSurveyCreate

#         from backend.app.database.schemas.users.users_collection import update_user
#         from backend.app.database.schemas.users.user_model import UserUpdate

#     except Exception as import_error:
#         # -----------------------------
#         # Fallback: store into existing db.surveys so nothing crashes
#         # -----------------------------
#         print(f"[SURVEY] Schema/service imports unavailable. Falling back to db.surveys. Reason: {import_error}")
#         try:
#             result = await db.surveys.insert_one(normalized)
#             return {
#                 "status": "success",
#                 "message": "Survey saved (fallback collection). Plan assignment not executed.",
#                 "inserted_id": str(result.inserted_id),
#                 "data": {
#                     "workout_days_per_week": workout_days_per_week,
#                     "include_cardio": include_cardio,
#                 },
#             }
#         except Exception as e:
#             print(f"[SURVEY FALLBACK ERROR] {type(e).__name__}: {e}")
#             raise HTTPException(
#                 status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#                 detail=f"Error saving survey data: {e}",
#             )

#     # -----------------------------
#     # Real path: store in user_surveys + assign plan
#     # -----------------------------
#     try:
#         # 1) Store survey in user_surveys (append-only)
#         #    We try the "full" create first. If your model doesn't have extra fields yet,
#         #    we fallback to the minimal required fields + raw.
#         try:
#             survey_doc = UserSurveyCreate(
#                 user_id=user_id,
#                 workout_days_per_week=workout_days_per_week,
#                 include_cardio=include_cardio,
#                 name=name,
#                 experience_level=experience_level,
#                 goal=goal,
#                 workout_duration_minutes=workout_duration_minutes,
#             )
#         except Exception as model_err:
#             print(f"[SURVEY] UserSurveyCreate missing fields (ok). Falling back to minimal fields. Reason: {model_err}")
#             survey_doc = UserSurveyCreate(
#                 user_id=user_id,
#                 workout_days_per_week=workout_days_per_week,
#                 include_cardio=include_cardio,
#                 raw=raw,  # if your model supports raw/metadata; if not, remove this line
#             )

#         created_survey = await create_user_survey(survey_doc)

#         # 2) Update user's "current survey" pointer (retakes naturally overwrite this pointer)
#         try:
#             await update_user(user_id, UserUpdate(latest_survey_id=str(created_survey.id)))
#         except Exception as pointer_err:
#             print(f"[SURVEY] Could not update latest_survey_id via update_user: {pointer_err}")

#         # 3) Assign/Update plan (service already deactivates existing plan by default)
#         new_plan = await assign_plan_for_user_from_latest_survey(user_id=user_id)

#         return {
#             "status": "success",
#             "message": "Survey stored and plan assigned.",
#             "survey_id": str(created_survey.id),
#             "plan_id": str(new_plan.id),
#             "template_plan_id": new_plan.template_plan_id,
#             "data": {
#                 "workout_days_per_week": workout_days_per_week,
#                 "include_cardio": include_cardio,
#             },
#         }

#     except HTTPException:
#         raise
#     except Exception as e:
#         print(f"[SURVEY STORE/ASSIGN ERROR] {type(e).__name__}: {e}")
#         raise HTTPException(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail=f"Error storing survey / assigning plan: {e}",
#         )



# ----------------------------------------------------
# New route for Jackson’s MongoDB integration
# ----------------------------------------------------
@app.post("/survey/store")
async def store_survey(raw: dict = Body(...)):
    """
    Stores survey data directly into MongoDB (trainer_app.surveys).
    """
    print(f"[SURVEY STORE] raw body: {raw}")

    try:
        # Insert document into MongoDB
        result = await db.surveys.insert_one(raw)

        return {
            "status": "success",
            "message": "Survey saved to MongoDB",
            "inserted_id": str(result.inserted_id)
        }

    except Exception as e:  
        print(f"[SURVEY STORE ERROR] {type(e).__name__}: {e}")  # full error name + message
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error saving survey data to MongoDB: {e}"
        )
# ----------------------------------------------------
# New route: Get all surveys from MongoDB
# ----------------------------------------------------
@app.get("/survey/all")
async def get_all_surveys():
    """
    Retrieve all surveys from MongoDB, with ObjectIds converted to strings.
    """
    try:
        cursor = db.surveys.find()
        surveys = await cursor.to_list(length=100)

        # Convert ObjectIds to strings
        for s in surveys:
            if "_id" in s:
                s["_id"] = str(s["_id"])

        return {"count": len(surveys), "surveys": surveys}

    except Exception as e:
        print(f"[SURVEY FETCH ERROR] {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching surveys: {e}"
        )

# =============================================================================
# Workout Generation Route
# =============================================================================
# This endpoint receives user data from the Flutter frontend and passes it to
# the workout generator. The generator creates a personalized workout based on
# the user's experience level, goals, available time, etc.
#
# Request body expects fields that match our MongoDB schema:
# Response structure:
# {
#   "status": "success",
#   "message": "Workout generated",
#   "workout": {
#     "workout": { ... workout details ... },
#     "program_day": 1,
#     "can_skip": true,
#     "skip_preview": "lower_body"
#   }
# }
# =============================================================================
@app.post("/workout/generate")
async def generate_user_workout(user_data: dict = Body(...)):
    # Debug logging to see what the frontend is sending
    print(f"[WORKOUT GENERATE] user_data: {user_data}")
    
    try:
        # Extract user_id from request, fall back to test_user if not provided
        user_id = user_data.get("user_id", "test_user")
        
        # Call the generator module - this is where the magic happens
        # The generator determines workout type based on program_id and workout count,
        # then creates exercises based on experience level and goals
        result = generate_workout(user_id=user_id, user_data=user_data)
        
        # Return standardized success response
        return {
            "status": "success",
            "message": "Workout generated",
            "workout": result
        }
        
    except Exception as e:
        # Log the full error for debugging
        print(f"[WORKOUT GENERATE ERROR] {type(e).__name__}: {e}")
        
        # Return 500 error with details (in production you'd want to hide internal errors)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating workout: {e}"
        )
    
# =============================================================================
# Skip Workout Route
# =============================================================================
# Advances to the next workout in the program rotation.
# Called when user wants to skip the current workout and see what's next.
# =============================================================================
@app.post("/workout/skip")
async def skip_user_workout(data: dict = Body(...)):
    print(f"[WORKOUT SKIP] data: {data}")
    
    try:
        user_id = data.get("user_id")
        current_day = data.get("current_day", 1)
        
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="user_id is required"
            )
        
        from .generator.generator import WorkoutGenerator
        
        generator = WorkoutGenerator(user_id)
        result = generator.generate_workout(workout_count_override=current_day)
        
        return {
            "status": "success", 
            "message": "Skipped to next workout",
            "workout": {
                "workout": result.workout.to_dict(),
                "program_day": current_day + 1,
                "can_skip": result.can_skip,
                "skip_preview": result.next_workout_type.value if result.next_workout_type else None,
            }
        }
        
    except Exception as e:
        print(f"[WORKOUT SKIP ERROR] {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error skipping workout: {e}"
        )