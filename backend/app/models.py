# backend/app/models.py

from pydantic import BaseModel, Field
from typing import Literal

class LoginRequest(BaseModel):
    email: str
    password: str

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

# Use Literal to constrain allowed values for intensity (cleanest with Pydantic v2)
Intensity = Literal["low", "medium", "high"]

class Workout(BaseModel):
    id: int
    title: str = Field(..., examples=["Upper Body Blast"])
    minutes: int = Field(..., ge=1, le=180, examples=[45])
    intensity: Intensity

class WorkoutCreate(BaseModel):
    title: str
    minutes: int
    # If you prefer a pattern instead of Literal, you could do:
    # intensity: str = Field(pattern="^(low|medium|high)$")
    intensity: Intensity
