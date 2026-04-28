"""
Database interface for workout generation.

This module provides MongoDB queries for the workout generator.
Uses synchronous PyMongo to work with the existing sync workout classes.
"""

import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(dotenv_path="backend/.env")

# MongoDB connection settings
MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DB = os.getenv("MONGODB_DB")
EXERCISES_COLLECTION = os.getenv("MONGODB_EXERCISE_COLLECTION", "exercises")
USER_SURVEYS_COLLECTION = os.getenv("MONGODB_USERS_SURVEY_COLLECTION", "user_surveys")
USER_WORKOUTS_COLLECTION = os.getenv("MONGODB_USER_WORKOUTS_COLLECTION", "user_workout_sessions")
USER_PLANS_COLLECTION = os.getenv("MONGODB_USER_PLANS_COLLECTION", "user_plans")
USERS_COLLECTION = os.getenv("MONGODB_USERS_COLLECTION", "users")

if not MONGODB_URI or not MONGODB_DB:
    raise RuntimeError("MONGODB_URI and MONGODB_DB must be set in environment variables.")


# Map Jackson's template_plan_id to generator's program_id
# This bridges the plan_assignment service with the workout generator
TEMPLATE_TO_PROGRAM = {
    "2day_upper_lower": 1,
    "2day_full_body_cardio": 2,
    "3day_push_pull_legs": 7,
    "3day_upper_cardio_lower": 4,
    "4day_upper_lower_split": 5,
    "4day_push_pull_legs_cardio_alt": 8,
    "5day_push_pull_legs": 9,
    "5day_upper_lower_cardio": 6,
    "6day_push_pull_legs": 7,  # cycles through PPL
    "6day_push_pull_legs_cardio_upper_lower": 10,
}


@dataclass
class UserData:
    """User profile data from the database."""
    user_id: str
    name: str
    experience_level: str  # "beginner", "intermediate", "advanced"
    goals: str  # "Build muscle", "Lose weight", "Tone muscle"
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
    last_weight: Optional[float]
    last_reps: Optional[int]
    last_duration: Optional[int]
    last_distance: Optional[float]
    personal_best_weight: Optional[float]
    completed_count: int


# Sync MongoDB client (separate from Motor async client used elsewhere)
_sync_client: Optional[MongoClient] = None


def get_sync_client() -> MongoClient:
    """Get or create the synchronous MongoDB client."""
    global _sync_client
    if _sync_client is None:
        _sync_client = MongoClient(MONGODB_URI)
    return _sync_client


def get_sync_db():
    """Get a reference to the database using sync client."""
    return get_sync_client()[MONGODB_DB]


class DatabaseInterface:
    """
    Interface for database operations.
    
    Uses synchronous PyMongo for compatibility with existing workout generation code.
    """
    
    def __init__(self):
        self._db = None
    
    @property
    def db(self):
        """Lazy-load database connection."""
        if self._db is None:
            self._db = get_sync_db()
        return self._db
    
    def get_user_survey(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Fetch the latest survey for a user.
        
        Args:
            user_id: The user's MongoDB ObjectId as string
            
        Returns:
            Survey document or None if not found
        """
        from bson import ObjectId
        
        surveys = self.db[USER_SURVEYS_COLLECTION]
        doc = surveys.find_one(
            {"user_id": ObjectId(user_id)},
            sort=[("created_at", -1)]
        )
        return doc
    
    def get_user_active_plan(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Fetch the user's active workout plan.
        
        Args:
            user_id: The user's MongoDB ObjectId as string
            
        Returns:
            Plan document or None if no active plan
        """
        from bson import ObjectId
        
        # First get the user to find their active_plan_id
        users = self.db[USERS_COLLECTION]
        user_doc = users.find_one({"_id": ObjectId(user_id)})
        
        if not user_doc or not user_doc.get("active_plan_id"):
            return None
        
        # Fetch the active plan
        plans = self.db[USER_PLANS_COLLECTION]
        plan_doc = plans.find_one({"_id": user_doc["active_plan_id"]})
        
        return plan_doc
    
    def get_user(self, user_id: str) -> Optional[UserData]:
        """
        Fetch user profile data by combining user doc, latest survey, and active plan.
        
        Args:
            user_id: The user's unique identifier
            
        Returns:
            UserData object or None if user not found
        """
        from bson import ObjectId
        
        # Get user document
        users = self.db[USERS_COLLECTION]
        user_doc = users.find_one({"_id": ObjectId(user_id)})
        
        if not user_doc:
            return None
        
        # Get latest survey for workout preferences
        survey = self.get_user_survey(user_id)
        
        if not survey:
            return None
        
        # Map survey fields to UserData
        goal_mapping = {
            "Build muscle": "build muscle",
            "Tone muscle": "tone muscle",  
            "Lose weight": "lose weight",
        }
        
        # Get program_id from active plan's template_plan_id
        program_id = self._get_program_id_from_plan(user_id, survey)
        
        if program_id is None:
            program_id = 1  # Default to program 1
        
        return UserData(
            user_id=str(user_doc["_id"]),
            name=survey.get("name", user_doc.get("display_name", "User")),
            experience_level=survey.get("experience_level", "intermediate").lower(),
            goals=goal_mapping.get(survey.get("goal"), "build muscle"),
            workout_location="gym",  # Default to gym, add to survey if needed
            duration=survey.get("workout_duration_minutes") or 60,
            cardio_preference=survey.get("include_cardio", True),
            days_per_week=survey.get("workout_days_per_week", 4),
            program_id=program_id,
        )
    
    def _get_program_id_from_plan(self, user_id: str, survey: Dict[str, Any]) -> int:
        """
        Get program_id from the user's active plan, or calculate from survey as fallback.
        
        Args:
            user_id: The user's unique identifier
            survey: The user's latest survey document
            
        Returns:
            program_id (1-10) for the workout generator
        """
        # Try to get from active plan first
        plan = self.get_user_active_plan(user_id)
        
        if plan and plan.get("template_plan_id"):
            template_id = plan["template_plan_id"]
            program_id = TEMPLATE_TO_PROGRAM.get(template_id)
            if program_id:
                return program_id
        
        # Fallback: calculate from survey data
        return self._determine_program_id(
            days_per_week=survey.get("workout_days_per_week") or 4,
            include_cardio=survey.get("include_cardio") if survey.get("include_cardio") is not None else True,
            goal=survey.get("goal") or "Build muscle"
        )
    
    def _determine_program_id(
        self, 
        days_per_week: int, 
        include_cardio: bool,
        goal: str
    ) -> int:
        """
        Determine the appropriate program based on user preferences.
        
        Fallback method when no active plan exists.
        """
        # Handle None values
        if days_per_week is None:
            days_per_week = 4
        if include_cardio is None:
            include_cardio = True
        if goal is None:
            goal = "Build muscle"
            
        if days_per_week <= 2:
            return 2 if include_cardio else 1
        elif days_per_week == 3:
            return 4 if include_cardio else 7
        elif days_per_week == 4:
            return 8 if include_cardio else 5
        elif days_per_week == 5:
            return 6 if include_cardio else 9
        else:  # 6 days
            return 10
    
    def get_user_workout_count(self, user_id: str) -> int:
        """
        Get the total number of completed workouts for a user.
        
        Args:
            user_id: The user's unique identifier
            
        Returns:
            Number of completed workouts
        """
        from bson import ObjectId
        
        sessions = self.db[USER_WORKOUTS_COLLECTION]
        count = sessions.count_documents({"user_id": ObjectId(user_id)})
        return count or 0  # Ensure it's never None
    
    def get_last_workout(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get the user's most recent completed workout.
        
        Args:
            user_id: The user's unique identifier
            
        Returns:
            Workout data dict or None if no previous workouts
        """
        from bson import ObjectId
        
        sessions = self.db[USER_WORKOUTS_COLLECTION]
        doc = sessions.find_one(
            {"user_id": ObjectId(user_id)},
            sort=[("date", -1)]
        )
        return doc
    
    def get_exercises_by_criteria(
        self,
        tags: Optional[List[str]] = None,
        exclude_tags: Optional[List[str]] = None,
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
            tags: Filter by tags - exercises must have ALL of these tags
            exclude_tags: Exclude exercises that have ANY of these tags
            muscle_group: Filter by primary muscle group
            exercise_tier: Filter by tier ("pillar", "accessory", "isolation")
            movement_type: Filter by movement type
            equipment: Filter by required equipment
            experience_level: Filter exercises appropriate for this level
            
        Returns:
            List of matching ExerciseData objects
        """
        exercises = self.db[EXERCISES_COLLECTION]
        
        query: Dict[str, Any] = {}
        
        if tags:
            query["tags"] = {"$all": tags}
        
        if exclude_tags:
            if "tags" in query:
                query["tags"]["$nin"] = exclude_tags
            else:
                query["tags"] = {"$nin": exclude_tags}
        
        if muscle_group:
            query["primary_muscle_group"] = muscle_group
        
        if exercise_tier:
            query["exercise_tier"] = exercise_tier
        
        if movement_type:
            query["movement_type"] = movement_type
        
        if equipment:
            query["equipment"] = {"$in": equipment}
        
        cursor = exercises.find(query)
        
        results: List[ExerciseData] = []
        for doc in cursor:
            results.append(ExerciseData(
                exercise_id=doc.get("exercise_id", ""),
                name=doc.get("name", ""),
                instructions=doc.get("instructions", ""),
                movement_type=doc.get("movement_type", ""),
                exercise_tier=doc.get("exercise_tier", ""),
                primary_muscle_group=doc.get("primary_muscle_group", ""),
                secondary_muscle_groups=doc.get("secondary_muscle_groups", []),
                equipment=doc.get("equipment", []),
                tags=doc.get("tags", []),
                thumbnail_url=doc.get("thumbnail_url"),
            ))
        
        return results
    
    def get_exercise_by_id(self, exercise_id: str) -> Optional[ExerciseData]:
        """
        Fetch a single exercise by its exercise_id.
        
        Args:
            exercise_id: The exercise's stable string identifier
            
        Returns:
            ExerciseData or None if not found
        """
        exercises = self.db[EXERCISES_COLLECTION]
        doc = exercises.find_one({"exercise_id": exercise_id})
        
        if not doc:
            return None
        
        return ExerciseData(
            exercise_id=doc.get("exercise_id", ""),
            name=doc.get("name", ""),
            instructions=doc.get("instructions", ""),
            movement_type=doc.get("movement_type", ""),
            exercise_tier=doc.get("exercise_tier", ""),
            primary_muscle_group=doc.get("primary_muscle_group", ""),
            secondary_muscle_groups=doc.get("secondary_muscle_groups", []),
            equipment=doc.get("equipment", []),
            tags=doc.get("tags", []),
            thumbnail_url=doc.get("thumbnail_url"),
        )
    
    def get_user_exercise_history(
        self, 
        user_id: str, 
        exercise_id: str
    ) -> Optional[UserExerciseHistory]:
        """
        Get user's history with a specific exercise.
        
        Aggregates data from user_workout_sessions to find:
        - Last weight/reps used
        - Personal best
        - How many times they've done this exercise
        
        Args:
            user_id: The user's unique identifier
            exercise_id: The exercise's unique identifier
            
        Returns:
            UserExerciseHistory or None if user hasn't done this exercise
        """
        from bson import ObjectId
        
        sessions = self.db[USER_WORKOUTS_COLLECTION]
        
        pipeline = [
            {"$match": {"user_id": ObjectId(user_id)}},
            {"$unwind": "$exercises"},
            {"$match": {"exercises.exercise_id": exercise_id}},
            {"$sort": {"date": -1}},
        ]
        
        results = list(sessions.aggregate(pipeline))
        
        if not results:
            return None
        
        latest = results[0]["exercises"]
        latest_sets = latest.get("sets", [])
        
        last_weight = None
        last_reps = None
        personal_best = None
        
        if latest_sets:
            last_set = latest_sets[-1]
            last_weight = last_set.get("weight")
            last_reps = last_set.get("reps")
        
        for result in results:
            for set_data in result["exercises"].get("sets", []):
                weight = set_data.get("weight", 0)
                if personal_best is None or weight > personal_best:
                    personal_best = weight
        
        return UserExerciseHistory(
            user_id=user_id,
            exercise_id=exercise_id,
            last_weight=last_weight,
            last_reps=last_reps,
            last_duration=None,
            last_distance=None,
            personal_best_weight=personal_best,
            completed_count=len(results),
        )
    
    def save_workout(self, workout_data: Dict[str, Any]) -> str:
        """
        Save a generated workout to the database.
        
        Args:
            workout_data: The workout data to save
            
        Returns:
            The ID of the saved workout
        """
        from bson import ObjectId
        from datetime import datetime, timezone
        
        sessions = self.db[USER_WORKOUTS_COLLECTION]
        
        session_doc = {
            "user_id": ObjectId(workout_data["user_id"]),
            "date": datetime.now(timezone.utc),
            "workout_key": workout_data.get("workout_type"),
            "workout_label": workout_data.get("workout_type", "").replace("_", " ").title(),
            "duration_minutes": workout_data.get("duration"),
            "exercises": [],
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        }
        
        result = sessions.insert_one(session_doc)
        return str(result.inserted_id)


# Singleton instance for the application
db = DatabaseInterface()