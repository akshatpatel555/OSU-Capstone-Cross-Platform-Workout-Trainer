from typing import List
from .models import Workout

# simple in-memory store for demo purposes
WORKOUTS: List[Workout] = [
    Workout(id=1, title="Full Body Starter", minutes=30, intensity="low"),
    Workout(id=2, title="HIIT Express", minutes=20, intensity="high"),
]
NEXT_ID = 3

def list_workouts() -> List[Workout]:
    return WORKOUTS

def add_workout(title: str, minutes: int, intensity: str) -> Workout:
    global NEXT_ID
    w = Workout(id=NEXT_ID, title=title, minutes=minutes, intensity=intensity)
    WORKOUTS.append(w)
    NEXT_ID += 1
    return w
