"""
Main workout generation module.

This module provides the primary interface for generating workouts
based on user data, programs, and history.
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass

from .programs import WorkoutType, get_program, get_next_workout_type
from .workout import Workout, create_workout
from .database import db, UserData


@dataclass
class GeneratedWorkout:
    """
    Container for a generated workout with metadata.
    
    Attributes:
        workout: The generated Workout object
        program_day: Which day in the program this represents
        can_skip: Whether this workout can be skipped
        next_workout_type: What type comes next if this is skipped
    """
    workout: Workout
    program_day: int
    can_skip: bool = True
    next_workout_type: Optional[WorkoutType] = None


class WorkoutGenerator:
    """
    Main class for generating user workouts.
    
    Handles the logic of determining what workout a user should
    receive based on their program and history.
    """
    
    def __init__(self, user_id: str):
        """
        Initialize generator for a specific user.
        
        Args:
            user_id: The user's unique identifier
        """
        self.user_id = user_id
        self._user_data: Optional[UserData] = None
        self._workout_count: int = 0
    
    def _load_user_data(self) -> None:
        """Load user data from the database."""
        try:
            self._user_data = db.get_user(self.user_id)
            self._workout_count = db.get_user_workout_count(self.user_id)
        except NotImplementedError:
            # Database not connected - use placeholder
            self._user_data = None
            self._workout_count = 0
    
    def _get_current_program_day(self) -> int:
        """
        Calculate which day of the program the user is on.
        
        Returns:
            The current day index in the program (0-indexed)
        """
        if not self._user_data:
            return 0
        
        program = get_program(self._user_data.program_id)
        return self._workout_count % len(program)
    
    def generate_workout(
        self,
        user_data: Optional[Dict[str, Any]] = None,
        workout_count_override: Optional[int] = None
    ) -> GeneratedWorkout:
        """
        Generate the next workout for the user.
        
        This is the main entry point for workout generation. It:
        1. Loads user data and workout history
        2. Determines the next workout type from the program
        3. Creates and returns the appropriate workout
        
        Args:
            user_data: Optional dict to override database user data
                      (useful for testing or when DB isn't ready)
            workout_count_override: Optional override for the user's workout count
        
        Returns:
            GeneratedWorkout containing the workout and metadata
        """
        # Load from database or use provided data
        if user_data and "workout_duration_minutes" in user_data:
            # Full test data provided - use it directly
            self._user_data = UserData(
                user_id=user_data.get("user_id", self.user_id),
                name=user_data.get("name", "User"),
                experience_level=user_data.get("experience_level", "intermediate").lower(),
                goals=user_data.get("goal", "general fitness"), 
                workout_location=user_data.get("workout_location", "gym"),
                duration=user_data.get("workout_duration_minutes") or 60,  
                cardio_preference=user_data.get("include_cardio", True),  
                days_per_week=user_data.get("workout_days_per_week", 4),  
                program_id=user_data.get("program_id", 1),
            )
        else:
            # Only user_id provided (or nothing) - fetch from database
            self._load_user_data()

        if workout_count_override is not None:
            self._workout_count = workout_count_override
        
        if not self._user_data:
            raise ValueError(f"Could not load data for user: {self.user_id}")
        
        # Determine what workout is next
        program_day = self._get_current_program_day()
        workout_type = get_next_workout_type(
            self._user_data.program_id, 
            program_day
        )
        
        # Calculate what would come next (for skip preview)
        next_day = (program_day + 1) % len(get_program(self._user_data.program_id))
        next_workout_type = get_next_workout_type(
            self._user_data.program_id,
            next_day
        )
        
        # Create the workout
        workout = create_workout(
            workout_type=workout_type,
            user_id=self.user_id,
            experience_level=self._user_data.experience_level,
            goals=self._user_data.goals,
            duration=self._user_data.duration,
        )
        
        return GeneratedWorkout(
            workout=workout,
            program_day=program_day,
            can_skip=True,
            next_workout_type=next_workout_type,
        )
    
    def skip_workout(self) -> GeneratedWorkout:
        """
        Skip the current workout and generate the next one.
        
        Advances the user's position in their program by one day
        and generates the new workout.
        
        Returns:
            GeneratedWorkout for the next day in the program
        """
        # In a real implementation, this would:
        # 1. Record that the workout was skipped
        # 2. Increment the user's workout count
        # 3. Generate the next workout
        self._workout_count += 1
        return self.generate_workout()
    
    def get_skip_preview(self) -> WorkoutType:
        """
        Preview what workout type would be next if current is skipped.
        
        Returns:
            The WorkoutType that would be generated on skip
        """
        if not self._user_data:
            self._load_user_data()
        
        if not self._user_data:
            return WorkoutType.FULL_BODY  # Default fallback
        
        next_day = (self._get_current_program_day() + 1) % len(
            get_program(self._user_data.program_id)
        )
        return get_next_workout_type(self._user_data.program_id, next_day)


def generate_workout(
    user_id: str,
    user_data: Optional[Dict[str, Any]] = None,
    workout_count_override: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Convenience function to generate a workout.
    
    This is the main entry point for the API/application layer.
    
    Args:
        user_id: The user's unique identifier
        user_data: Optional dict to override database user data
        workout_count_override: Optional override for the user's workout count
        
    Returns:
        Dictionary containing workout data ready for API response
    """
    generator = WorkoutGenerator(user_id)
    result = generator.generate_workout(
        user_data,
        workout_count_override=workout_count_override,
    )
    
    return {
        "workout": result.workout.to_dict(),
        "program_day": result.program_day + 1,  # 1-indexed for display
        "can_skip": result.can_skip,
        "skip_preview": result.next_workout_type.value if result.next_workout_type else None,
    }