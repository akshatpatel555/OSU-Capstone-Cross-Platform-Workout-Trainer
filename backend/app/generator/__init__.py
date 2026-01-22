"""
Workout Generator Package

A workout generation system that creates personalized workouts
based on user goals, experience level, and training programs.

Main entry points:
    - generate_workout(): Generate a workout for a user
    - WorkoutGenerator: Class for more control over generation
    
Example usage:
    from workout_generator import generate_workout
    
    # With user data dict (when DB isn't connected)
    user_data = {
        "_user_id": "user001",
        "name": "John Doe",
        "experience_level": "intermediate",
        "goals": "build muscle",
        "duration": 60,
        "program_id": 7,  # Push/Pull/Legs
    }
    
    workout = generate_workout("user001", user_data=user_data)
    print(workout)
    
    # With database connection
    workout = generate_workout("user001")
"""

from .generator import generate_workout, WorkoutGenerator, GeneratedWorkout
from .workout import (
    Workout,
    PushWorkout,
    PullWorkout,
    LegsWorkout,
    UpperBodyWorkout,
    LowerBodyWorkout,
    FullBodyWorkout,
    CardioWorkout,
    create_workout,
)
from .exercise import Exercise, TrackingType
from .programs import WorkoutType, WORKOUT_PROGRAMS, get_program, get_next_workout_type
from .database import DatabaseInterface, UserData, ExerciseData, UserExerciseHistory

__all__ = [
    # Main entry points
    "generate_workout",
    "WorkoutGenerator",
    "GeneratedWorkout",
    
    # Workout classes
    "Workout",
    "PushWorkout",
    "PullWorkout", 
    "LegsWorkout",
    "UpperBodyWorkout",
    "LowerBodyWorkout",
    "FullBodyWorkout",
    "CardioWorkout",
    "create_workout",
    
    # Exercise
    "Exercise",
    "TrackingType",
    
    # Programs
    "WorkoutType",
    "WORKOUT_PROGRAMS",
    "get_program",
    "get_next_workout_type",
    
    # Database (for extending)
    "DatabaseInterface",
    "UserData",
    "ExerciseData",
    "UserExerciseHistory",
]

__version__ = "0.1.0"
