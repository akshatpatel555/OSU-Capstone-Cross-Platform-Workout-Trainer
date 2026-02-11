from fastapi import FastAPI, HTTPException, status, Body
from fastapi.middleware.cors import CORSMiddleware
from .models import LoginRequest, LoginResponse, Workout, WorkoutCreate
from .data import list_workouts, add_workout
from backend.database import db
from .generator.generator import generate_workout
from bson import ObjectId
from fastapi import HTTPException, status
from fastapi.responses import JSONResponse


app = FastAPI(title="Personal Trainer Demo API", version="0.1.0")

# allow Flutter during dev (we can tighten later)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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