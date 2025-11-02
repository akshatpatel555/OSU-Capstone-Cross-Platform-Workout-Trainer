from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from .models import LoginRequest, LoginResponse, Workout, WorkoutCreate
from .data import list_workouts, add_workout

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
