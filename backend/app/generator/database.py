"""
Database interface for workout generation.

This module provides stub implementations for database queries.
Replace with actual database connections when the database is ready.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class UserData:
    """User profile data from the database."""
    user_id: str
    name: str
    experience_level: str  # "beginner", "intermediate", "advanced"
    goals: str  # "build muscle", "lose weight", "improve endurance", etc.
    workout_location: str  # "gym", "home"
    duration: int  # workout duration in minutes
    cardio_preference: bool
    days_per_week: int
    program_id: int  # 1-10, references WORKOUT_PROGRAMS


@dataclass 
class ExerciseData:
    """Exercise data from the database."""
    exercise_id: str
    name: str
    instructions: str
    movement_type: str  # "press", "pull", "squat", "hinge", "carry", "cardio"
    exercise_tier: str  # "pillar", "accessory", "isolation"
    primary_muscle_group: str
    secondary_muscle_groups: List[str]
    equipment: List[str]
    tags: List[str]
    thumbnail_url: Optional[str] = None


@dataclass
class UserExerciseHistory:
    """User's previous performance with an exercise."""
    user_id: str
    exercise_id: str
    last_weight: Optional[float]  # in lbs or kg based on user preference
    last_reps: Optional[int]
    last_duration: Optional[int]  # in seconds, for timed exercises
    last_distance: Optional[float]  # for cardio exercises
    personal_best_weight: Optional[float]
    completed_count: int  # how many times user has done this exercise


class DatabaseInterface:
    """
    Interface for database operations.
    
    This is a stub implementation. Replace methods with actual
    database queries when the database is connected.
    """
    
    def get_user(self, user_id: str) -> Optional[UserData]:
        """
        Fetch user profile data.
        
        Args:
            user_id: The user's unique identifier
            
        Returns:
            UserData object or None if user not found
        """
        # TODO: Replace with actual database query
        # Example: return self.db.users.find_one({"_user_id": user_id})
        raise NotImplementedError("Database not connected")
    
    def get_user_workout_count(self, user_id: str) -> int:
        """
        Get the total number of completed workouts for a user.
        
        Used to determine where the user is in their program rotation.
        
        Args:
            user_id: The user's unique identifier
            
        Returns:
            Number of completed workouts
        """
        # TODO: Replace with actual database query
        raise NotImplementedError("Database not connected")
    
    def get_last_workout(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get the user's most recent completed workout.
        
        Args:
            user_id: The user's unique identifier
            
        Returns:
            Workout data dict or None if no previous workouts
        """
        # TODO: Replace with actual database query
        raise NotImplementedError("Database not connected")
    
    def get_exercises_by_criteria(
        self,
        tags: Optional[List[str]] = None,
        muscle_group: Optional[str] = None,
        exercise_tier: Optional[str] = None,
        movement_type: Optional[str] = None,
        equipment: Optional[List[str]] = None,
        experience_level: Optional[str] = None,
    ) -> List[ExerciseData]:
        """
        Query exercises matching the given criteria.
        
        All parameters are optional filters. Exercises must match ALL
        provided criteria (AND logic).
        
        Args:
            tags: Filter by tags (e.g., ["upper_body", "compound"])
            muscle_group: Filter by primary muscle group
            exercise_tier: Filter by tier ("pillar", "accessory", "isolation")
            movement_type: Filter by movement type
            equipment: Filter by required equipment
            experience_level: Filter exercises appropriate for this level
            
        Returns:
            List of matching ExerciseData objects
        """
        # TODO: Replace with actual database query
        # Example query structure for MongoDB:
        # query = {}
        # if tags:
        #     query["tags"] = {"$all": tags}
        # if muscle_group:
        #     query["primary_muscle_group"] = muscle_group
        # if exercise_tier:
        #     query["exercise_tier"] = exercise_tier
        # return list(self.db.exercises.find(query))
        raise NotImplementedError("Database not connected")
    
    def get_user_exercise_history(
        self, 
        user_id: str, 
        exercise_id: str
    ) -> Optional[UserExerciseHistory]:
        """
        Get user's history with a specific exercise.
        
        Args:
            user_id: The user's unique identifier
            exercise_id: The exercise's unique identifier
            
        Returns:
            UserExerciseHistory or None if user hasn't done this exercise
        """
        # TODO: Replace with actual database query
        raise NotImplementedError("Database not connected")
    
    def save_workout(self, workout_data: Dict[str, Any]) -> str:
        """
        Save a generated workout to the database.
        
        Args:
            workout_data: The workout data to save
            
        Returns:
            The ID of the saved workout
        """
        # TODO: Replace with actual database insert
        raise NotImplementedError("Database not connected")


# Singleton instance for the application
db = DatabaseInterface()
