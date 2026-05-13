# backend/app/main.py
from typing import Optional, Any, Dict, List
from fastapi import FastAPI, HTTPException, status, Body
from fastapi.middleware.cors import CORSMiddleware
from bson import ObjectId
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr
from ..database import db
from .models import LoginRequest, LoginResponse, Workout, WorkoutCreate
from .data import list_workouts, add_workout
from .generator.generator import generate_workout
from fastapi import Path
from datetime import datetime, timezone
import os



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
# @app.post("/survey")
# async def receive_survey(raw: dict = Body(...)):
#     """
#     Receives survey data from Flutter and returns clean JSON.
#     """
#     print(f"[SURVEY DEBUG] raw body: {raw}")

#     days_per_week = int(raw.get("days_per_week", 0))
#     include_cardio = bool(raw.get("include_cardio", False))

#     # Return plain dictionary, not stringified JSON
#     payload = {
#         "status": "success",
#         "message": "Survey received",
#         "data": {
#             "days_per_week": days_per_week,
#             "include_cardio": include_cardio
#         }
#     }

#     return JSONResponse(content=payload)


# ---------------------------------------------
# New route from Jackson (Survey submission)
# ---------------------------------------------
# ---------------------------------------------
# Survey route (store survey + assign plan)
# ---------------------------------------------
@app.post("/survey")
async def receive_survey(raw: dict = Body(...)):
    """
    Stores a survey submission in user_surveys, updates users.latest_survey_id,
    then assigns the correct workout template plan by creating a user_plans doc
    and updating users.active_plan_id.

    - Inserts a NEW survey doc every time (keeps history)
    - Retakes naturally work because latest_survey_id is overwritten to newest
    - Plan assignment is based ONLY on:
        - workout_days_per_week
        - include_cardio
    """
    try:
        # -------------------------
        # Normalize keys (compat)
        # -------------------------
        user_id = raw.get("user_id")

        name = raw.get("name")
        experience_level = raw.get("experience_level") or raw.get("experienceLevel")
        goal = raw.get("goal")

        workout_duration_minutes = raw.get("workout_duration_minutes") or raw.get("workoutDurationMinutes")

        workout_days_per_week = (
            raw.get("workout_days_per_week")
            or raw.get("workoutDaysPerWeek")
            or raw.get("days_per_week")
        )

        include_cardio = raw.get("include_cardio")
        if include_cardio is None:
            include_cardio = raw.get("includeCardio")

        version = raw.get("version", 1)
        source = raw.get("source")  # optional

        # -------------------------
        # Basic validation
        # -------------------------
        if not user_id:
            raise HTTPException(status_code=400, detail="user_id is required")
        if not name:
            raise HTTPException(status_code=400, detail="name is required")
        if not experience_level:
            raise HTTPException(status_code=400, detail="experience_level is required")
        if not goal:
            raise HTTPException(status_code=400, detail="goal is required")
        if workout_duration_minutes is None:
            raise HTTPException(status_code=400, detail="workout_duration_minutes is required")
        if workout_days_per_week is None:
            raise HTTPException(status_code=400, detail="workout_days_per_week is required")
        if include_cardio is None:
            raise HTTPException(status_code=400, detail="include_cardio is required")

        # -------------------------
        # Normalize types
        # -------------------------
        workout_duration_minutes = int(workout_duration_minutes)
        workout_days_per_week = int(workout_days_per_week)
        version = int(version)

        if isinstance(include_cardio, str):
            include_cardio = include_cardio.strip().lower() in ("1", "true", "yes", "y", "t")
        else:
            include_cardio = bool(include_cardio)

        # -------------------------
        # 1) Store survey (history)
        # -------------------------
        from backend.app.database.schemas.user_surveys import create_user_survey
        from backend.app.database.schemas.user_surveys.user_survey_model import UserSurveyCreate

        created_survey = await create_user_survey(
            UserSurveyCreate(
                user_id=user_id,
                name=name,
                experience_level=experience_level,
                goal=goal,
                workout_duration_minutes=workout_duration_minutes,
                include_cardio=include_cardio,
                workout_days_per_week=workout_days_per_week,
                version=version,
                source=source,
            )
        )

        # -------------------------
        # 2) Assign plan from latest survey
        # -------------------------
        from backend.app.services.plan_assignment import assign_plan_for_user_from_latest_survey

        created_plan = await assign_plan_for_user_from_latest_survey(user_id=user_id)

        # -------------------------
        # Response
        # -------------------------
        return {
            "status": "success",
            "message": "Survey stored, latest_survey_id updated, and plan assigned",
            "survey_id": str(created_survey.id),
            "plan_id": str(created_plan.id),
            "template_plan_id": created_plan.template_plan_id,
            "active_plan_id": str(created_plan.id),
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"[SURVEY ERROR] {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error storing survey / assigning plan: {e}",
        )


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

        # Optional override — lets the client regenerate the same program day
        # (e.g. regenerate current workout) without advancing the counter.
        workout_count_override = user_data.get("workout_count_override")

        # Call the generator module - this is where the magic happens
        # The generator determines workout type based on program_id and workout count,
        # then creates exercises based on experience level and goals
        result = generate_workout(
            user_id=user_id,
            user_data=user_data,
            workout_count_override=workout_count_override,
        )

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

# ----------------------------------------------------
# New route: Get one exercise by ID
# ----------------------------------------------------
@app.get("/exercises/{exercise_id}")
async def get_exercise(exercise_id: str = Path(...)):
    """
    Fetch a single exercise from MongoDB by its ID.
    Used by the Individual Exercise Screen in Flutter.
    """
    try:
        doc = await db.exercises.find_one({"_id": ObjectId(exercise_id)})

        if not doc:
            raise HTTPException(status_code=404, detail="Exercise not found")

        # Convert ObjectId to string
        doc["_id"] = str(doc["_id"])

        return {
            "id": doc["_id"],
            "name": doc.get("name", ""),
            "description": doc.get("instructions", ""),
            "thumbnail_url": doc.get("thumbnail_url") or doc.get("thumbnail"),
        }

    except Exception as e:
        print(f"[EXERCISE FETCH ERROR] {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching exercise: {e}"
        )
    
# =============================================================================
# Prescribe Exercise Route
# =============================================================================
# Returns a single exercise enriched with personalized sets, reps, and
# recommended weight for the given user based on their goals and history.
# Used by the exercise picker so added/swapped exercises get pre-populated.
# =============================================================================
@app.get("/exercises/{exercise_id}/prescribe")
async def prescribe_exercise(exercise_id: str, user_id: str):
    try:
        from .generator.exercise import Exercise
        from .generator.database import db as gen_db

        # The /exercises endpoint returns MongoDB _id as "exercise_id",
        # but the Exercise class expects the stable exercise_id field.
        # Resolve via async lookup before handing off to the sync class.
        real_exercise_id = exercise_id
        try:
            doc = await db.exercises.find_one(
                {"_id": ObjectId(exercise_id)}, {"exercise_id": 1}
            )
            if doc and doc.get("exercise_id"):
                real_exercise_id = doc["exercise_id"]
        except Exception:
            pass  # Not a valid ObjectId — use as-is

        # Reuse the generator's DB interface — handles goal mapping, plan
        # lookup, etc. exactly the same way full workout generation does.
        user_data = gen_db.get_user(user_id)
        goals = user_data.goals if user_data else "general fitness"

        exercise = Exercise(
            exercise_id=real_exercise_id,
            user_id=user_id,
            user_goals=goals,
        )

        return {"status": "success", "exercise": exercise.to_dict()}

    except Exception as e:
        print(f"[PRESCRIBE ERROR] {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=500, detail=f"Error prescribing exercise: {e}",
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

        # Pass the full request data so the generator loads duration and other
        # preferences from MongoDB rather than falling back to defaults.
        result = generator.generate_workout(
            user_data=data,
            workout_count_override=current_day,
        )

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

def _to_object_id(value: str) -> ObjectId:
    """Best-effort conversion to ObjectId with a clean error message."""
    try:
        return ObjectId(str(value))
    except Exception:
        raise HTTPException(status_code=400, detail="user_id must be a valid Mongo ObjectId string")

class CompleteWorkoutRequest(BaseModel):
    user_id: str
    workout: Dict[str, Any]

@app.post("/workout/complete")
async def complete_user_workout(payload: CompleteWorkoutRequest):
    """
    Stores a completed workout in MongoDB `user_workout_sessions`, attached to the correct user.
    """
    try:
        if not payload.user_id:
            raise HTTPException(status_code=400, detail="user_id is required")

        wrapper = payload.workout or {}

        # Support both shapes:
        # - { workout: { ... }, program_day: ..., can_skip: ... }
        # - { workout_type: ..., exercises: ... } (direct)
        workout_meta = (wrapper.get("workout") if isinstance(wrapper, dict) else None)
        if not isinstance(workout_meta, dict):
            workout_meta = wrapper

        workout_type = workout_meta.get("workout_type")
        duration = workout_meta.get("duration")
        if not workout_type:
            raise HTTPException(status_code=400, detail="workout.workout_type is required")
        if duration is None:
            raise HTTPException(status_code=400, detail="workout.duration is required")

        # Prefer logged state from the UI if provided
        logged_exercises = workout_meta.get("logged_exercises") or []
        session_exercises: List[Dict[str, Any]] = []

        if isinstance(logged_exercises, list) and logged_exercises:
            for ex in logged_exercises:
                if not isinstance(ex, dict):
                    continue
                ex_id = ex.get("exercise_id") or ex.get("id")
                sets = ex.get("sets") or []
                session_exercises.append(
                    {
                        "exercise_id": str(ex_id) if ex_id is not None else None,
                        "name": ex.get("name"),
                        "sets": sets if isinstance(sets, list) else [],
                    }
                )
        else:
            # Fallback to the raw exercises list from the generated workout
            raw_exercises = workout_meta.get("exercises") or []
            if isinstance(raw_exercises, list):
                for ex in raw_exercises:
                    if not isinstance(ex, dict):
                        continue
                    ex_id = ex.get("exercise_id") or ex.get("id")
                    session_exercises.append(
                        {
                            "exercise_id": str(ex_id) if ex_id is not None else None,
                            "name": ex.get("name"),
                            "sets": [],  # UI isn't sending per-set details yet in this fallback
                        }
                    )

        # Attach plan_instance_id if present on the user
        plan_instance_id: Optional[str] = None
        try:
            users_name = os.getenv("MONGODB_USERS_COLLECTION", "users")
            users = db[users_name]
            user_doc = await users.find_one({"_id": _to_object_id(payload.user_id)}, {"active_plan_id": 1})
            if user_doc and user_doc.get("active_plan_id"):
                plan_instance_id = str(user_doc["active_plan_id"])
        except Exception as plan_lookup_err:
            print(f"[WORKOUT COMPLETE] plan lookup skipped: {type(plan_lookup_err).__name__}: {plan_lookup_err}")

        workout_label = str(workout_type).replace("_", " ").title()
        now = datetime.now(timezone.utc)

        sessions_name = os.getenv("MONGODB_USER_WORKOUTS_COLLECTION", "user_workout_sessions")
        sessions = db[sessions_name]

        doc = {
            "user_id": _to_object_id(payload.user_id),
            "plan_instance_id": _to_object_id(plan_instance_id) if plan_instance_id else None,
            # "plan_instance_id": plan_instance_id,
            # "completed_at": now,
            "date": now,
            "workout_key": str(workout_type),
            "workout_label": workout_label,
            "duration_minutes": int(duration),
            "program_day": wrapper.get("program_day"),
            "can_skip": wrapper.get("can_skip"),
            "workout_meta": workout_meta,
            "exercises": session_exercises,
            "created_at": now,
            "updated_at": now,
        }

        result = await sessions.insert_one(doc)

        return {
            "status": "success",
            "message": "Workout session stored",
            "session_id": str(result.inserted_id),
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"[WORKOUT COMPLETE ERROR] {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail=f"Error storing workout session: {e}")

@app.get("/exercises")
async def get_exercises(muscle_group: Optional[str] = None):
    """
    Returns all exercises from the database, optionally filtered by muscle_group.
    Used to populate the exercise picker in the workout overview screen.
    """
    try:
        query = {}
        if muscle_group:
            query["muscle_group"] = muscle_group

        projection = {
            "_id": 1,
            "name": 1,
            "muscle_group": 1,
            "exercise_tier": 1,
            "thumbnail_url": 1,
            "instructions": 1,
        }

        cursor = db.exercises.find(query, projection)
        docs = await cursor.to_list(length=500)

        for doc in docs:
            doc["exercise_id"] = str(doc.pop("_id"))

        return {"status": "success", "exercises": docs}

    except Exception as e:
        print(f"[EXERCISES FETCH ERROR] {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching exercises: {e}",
        )


# ----------------------------------------------------
# Workout dashboard stats
# ----------------------------------------------------
@app.get("/workout/dashboard-stats/{user_id}")
async def get_workout_dashboard_stats(user_id: str = Path(...)):
    """
    Returns dashboard stats for a user.
    Stats included:
    - workouts_completed
    - total_minutes_worked_out
    - current_streak
    Current streak is calculated using unique workout dates.
    Multiple workouts on the same day count as one streak day.
    """
    try:
        user_object_id = _to_object_id(user_id)
        sessions_name = os.getenv(
            "MONGODB_USER_WORKOUTS_COLLECTION",
            "user_workout_sessions",
        )
        sessions = db[sessions_name]
        session_docs = await sessions.find(
            {"user_id": user_object_id},
            {
                "date": 1,
                "completed_at": 1,
                "duration_minutes": 1,
            },
        ).to_list(length=None)
        workouts_completed = len(session_docs)
        total_minutes_worked_out = 0
        completed_dates = set()
        for session in session_docs:
            duration = session.get("duration_minutes") or 0
            try:
                total_minutes_worked_out += int(duration)
            except (TypeError, ValueError):
                pass
            # Prefer schema-safe field: date
            workout_date = session.get("date")
            # Fallback for older documents if they used completed_at
            if workout_date is None:
                workout_date = session.get("completed_at")
            if workout_date:
                completed_dates.add(workout_date.date())
        # Calculate current streak
        current_streak = 0
        if completed_dates:
            today = datetime.now(timezone.utc).date()
            # If user worked out today, streak starts today.
            # Otherwise, start from their most recent workout date.
            streak_day = today if today in completed_dates else max(completed_dates)
            while streak_day in completed_dates:
                current_streak += 1
                streak_day = streak_day.fromordinal(streak_day.toordinal() - 1)
        return {
            "status": "success",
            "dashboard_stats": {
                "workouts_completed": workouts_completed,
                "total_minutes_worked_out": total_minutes_worked_out,
                "current_streak": current_streak,
            },
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"[DASHBOARD STATS ERROR] {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching dashboard stats: {e}",
        )


# ----------------------------------------------------
# Workout analytics
# ----------------------------------------------------
@app.get("/workout/analytics/{user_id}")
async def get_workout_analytics(user_id: str = Path(...)):
    """
    Returns workout analytics for a user.
    Analytics included:
    - total completed workouts
    - total weight lifted across all completed workouts
    - total weight lifted per body group
    - completed sets per body group
    Body group mapping:
    - chest -> chest
    - back -> back
    - biceps -> biceps
    - triceps -> triceps
    - shoulders -> shoulders
    - quads/hamstrings/calves -> legs
    """
    try:
        user_object_id = _to_object_id(user_id)
        sessions_name = os.getenv(
            "MONGODB_USER_WORKOUTS_COLLECTION",
            "user_workout_sessions",
        )
        exercises_name = os.getenv(
            "MONGODB_EXERCISE_COLLECTION",
            "exercises",
        )
        sessions = db[sessions_name]
        exercises_collection = db[exercises_name]
        # Pull all completed workout sessions for this user
        session_docs = await sessions.find({"user_id": user_object_id}).to_list(length=None)
        total_completed_workouts = len(session_docs)
        total_weight_lifted = 0.0
        body_group_totals = {
            "chest": {"total_weight_lifted": 0.0, "completed_sets": 0},
            "back": {"total_weight_lifted": 0.0, "completed_sets": 0},
            "biceps": {"total_weight_lifted": 0.0, "completed_sets": 0},
            "triceps": {"total_weight_lifted": 0.0, "completed_sets": 0},
            "legs": {"total_weight_lifted": 0.0, "completed_sets": 0},
            "shoulders": {"total_weight_lifted": 0.0, "completed_sets": 0},
        }
        # Cache exercise_id -> body group so we do not query Mongo repeatedly
        exercise_group_cache: Dict[str, Optional[str]] = {}
        def normalize_body_group(primary_group: Optional[str]) -> Optional[str]:
            if not primary_group:
                return None
            group = primary_group.lower().strip()
            if group in {"quads", "hamstrings", "calves"}:
                return "legs"
            if group in {"chest", "back", "biceps", "triceps", "shoulders"}:
                return group
            return None
        async def get_body_group_for_exercise(exercise_id: str) -> Optional[str]:
            if exercise_id in exercise_group_cache:
                return exercise_group_cache[exercise_id]
            exercise_doc = await exercises_collection.find_one(
                {"exercise_id": exercise_id},
                {"primary_muscle_group": 1},
            )
            if not exercise_doc:
                exercise_group_cache[exercise_id] = None
                return None
            body_group = normalize_body_group(
                exercise_doc.get("primary_muscle_group")
            )
            exercise_group_cache[exercise_id] = body_group
            return body_group
        for session in session_docs:
            performed_exercises = session.get("exercises", [])
            if not isinstance(performed_exercises, list):
                continue
            for performed_exercise in performed_exercises:
                if not isinstance(performed_exercise, dict):
                    continue
                exercise_id = performed_exercise.get("exercise_id")
                if not exercise_id:
                    continue
                body_group = await get_body_group_for_exercise(str(exercise_id))
                if body_group is None:
                    continue
                sets = performed_exercise.get("sets", [])
                if not isinstance(sets, list):
                    continue
                for set_data in sets:
                    if not isinstance(set_data, dict):
                        continue
                    # Support both current frontend shape and schema shape
                    completed = set_data.get("completed")
                    if completed is None:
                        completed = set_data.get("is_completed", False)
                    if completed is not True:
                        continue
                    weight = set_data.get("weight") or 0
                    reps = set_data.get("reps") or 0
                    try:
                        weight = float(weight)
                        reps = int(reps)
                    except (TypeError, ValueError):
                        continue
                    lifted = weight * reps
                    total_weight_lifted += lifted
                    body_group_totals[body_group]["total_weight_lifted"] += lifted
                    body_group_totals[body_group]["completed_sets"] += 1
        return {
            "status": "success",
            "analytics": {
                "total_completed_workouts": total_completed_workouts,
                "total_weight_lifted": round(total_weight_lifted, 2),
                "body_groups": {
                    group: {
                        "total_weight_lifted": round(values["total_weight_lifted"], 2),
                        "completed_sets": values["completed_sets"],
                    }
                    for group, values in body_group_totals.items()
                },
            },
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"[WORKOUT ANALYTICS ERROR] {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching workout analytics: {e}",
        )
