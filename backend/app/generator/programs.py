# backend/app/generator/programs.py
"""
Workout program definitions.

Programs define the rotation of workout types for each training plan.
Users progress through their program sequentially, regardless of calendar days.
"""

from enum import Enum
from typing import List


class WorkoutType(Enum):
    """Types of workouts available in the system."""
    PUSH = "push"
    PULL = "pull"
    LEGS = "legs"
    UPPER_BODY = "upper_body"
    LOWER_BODY = "lower_body"
    FULL_BODY = "full_body"
    CARDIO = "cardio"


# Program definitions: each program is a list of WorkoutTypes in order
WORKOUT_PROGRAMS = {
    1: [WorkoutType.UPPER_BODY, WorkoutType.LOWER_BODY],
    2: [WorkoutType.FULL_BODY, WorkoutType.CARDIO],
    3: [WorkoutType.FULL_BODY, WorkoutType.CARDIO, WorkoutType.FULL_BODY, WorkoutType.CARDIO],
    4: [WorkoutType.UPPER_BODY, WorkoutType.CARDIO, WorkoutType.LOWER_BODY],
    5: [WorkoutType.UPPER_BODY, WorkoutType.LOWER_BODY, WorkoutType.UPPER_BODY, WorkoutType.LOWER_BODY],
    6: [WorkoutType.UPPER_BODY, WorkoutType.LOWER_BODY, WorkoutType.CARDIO, 
        WorkoutType.UPPER_BODY, WorkoutType.LOWER_BODY],
    7: [WorkoutType.PUSH, WorkoutType.PULL, WorkoutType.LEGS],
    8: [WorkoutType.PUSH, WorkoutType.PULL, WorkoutType.LEGS, WorkoutType.CARDIO],
    9: [WorkoutType.PUSH, WorkoutType.PULL, WorkoutType.LEGS, 
        WorkoutType.UPPER_BODY, WorkoutType.LOWER_BODY],
    10: [WorkoutType.PUSH, WorkoutType.PULL, WorkoutType.LEGS, 
         WorkoutType.CARDIO, WorkoutType.UPPER_BODY, WorkoutType.LOWER_BODY],
}


def get_program(program_id: int) -> List[WorkoutType]:
    """
    Get the workout rotation for a specific program.
    
    Args:
        program_id: The program number (1-10)
        
    Returns:
        List of WorkoutTypes defining the program rotation
        
    Raises:
        ValueError: If program_id is not valid
    """
    if program_id not in WORKOUT_PROGRAMS:
        raise ValueError(f"Invalid program_id: {program_id}. Must be 1-10.")
    return WORKOUT_PROGRAMS[program_id]


def get_next_workout_type(program_id: int, current_day_index: int) -> WorkoutType:
    """
    Determine the next workout type based on program and progress.
    
    Args:
        program_id: The user's selected program (1-10)
        current_day_index: How many workouts the user has completed in this cycle
        
    Returns:
        The WorkoutType for the next workout
    """
    program = get_program(program_id)
    # Cycle through the program using modulo
    return program[current_day_index % len(program)]
