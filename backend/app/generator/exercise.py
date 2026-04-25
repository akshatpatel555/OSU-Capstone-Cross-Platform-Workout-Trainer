"""
Exercise class for individual exercises within a workout.

Each Exercise object represents a single exercise with its prescribed
sets, reps, and recommended weight based on user goals and history.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from enum import Enum

from .database import db, ExerciseData, UserExerciseHistory


class TrackingType(Enum):
    """How an exercise's performance is tracked."""
    WEIGHT_REPS = "weight_reps"  # e.g., bench press: 135lbs x 10 reps
    TIME = "time"  # e.g., plank: 60 seconds
    TIME_DISTANCE = "time_distance"  # e.g., treadmill: 20 min, 2 miles
    REPS_ONLY = "reps_only"  # e.g., bodyweight exercises


# Rep ranges based on user goals
GOAL_REP_RANGES = {
    "build muscle": {"min_reps": 8, "max_reps": 12, "sets": 4},
    "lose weight": {"min_reps": 12, "max_reps": 15, "sets": 3},
    "improve endurance": {"min_reps": 15, "max_reps": 20, "sets": 3},
    "build strength": {"min_reps": 4, "max_reps": 6, "sets": 5},
    "general fitness": {"min_reps": 10, "max_reps": 12, "sets": 3},
}

# Movement types that use time-based tracking
TIMED_MOVEMENTS = ["plank", "hold", "carry", "cardio"]


@dataclass
class Exercise:
    """
    Represents a single exercise in a workout.
    
    Attributes:
        exercise_id: Unique identifier for the exercise
        user_id: The user this exercise is generated for
        user_goals: The user's training goals (e.g., "build muscle")
        name: Display name of the exercise
        instructions: How to perform the exercise
        sets: Number of sets to perform
        reps: Target rep range (e.g., "8-12" or "60 sec")
        recommended_weight: Suggested weight based on history
        tracking_type: How to track this exercise
        previous_performance: User's last performance (if exists)
        exercise_tier: pillar, accessory, or isolation
        thumbnail_url: Optional image URL
    """
    exercise_id: str
    user_id: str
    user_goals: str = "general fitness"
    name: str = ""
    instructions: str = ""
    sets: int = 3
    reps: str = ""
    recommended_weight: Optional[float] = None
    tracking_type: TrackingType = TrackingType.WEIGHT_REPS
    previous_performance: Optional[Dict[str, Any]] = None
    exercise_tier: str = ""
    thumbnail_url: Optional[str] = None
    
    # Internal data not exposed directly
    _exercise_data: Optional[ExerciseData] = field(default=None, repr=False)
    _user_history: Optional[UserExerciseHistory] = field(default=None, repr=False)
    
    def __post_init__(self):
        """Load exercise data and generate prescription after initialization."""
        self._load_exercise_data()
        self._load_user_history()
        self._generate_prescription()
    
    def _load_exercise_data(self) -> None:
        """Load exercise details from the database."""
        exercise_data = db.get_exercise_by_id(self.exercise_id)
        
        if exercise_data:
            self._exercise_data = exercise_data
            # Populate fields from database if not already set
            if not self.name:
                self.name = exercise_data.name
            if not self.instructions:
                self.instructions = exercise_data.instructions
            if not self.exercise_tier:
                self.exercise_tier = exercise_data.exercise_tier
            if not self.thumbnail_url:
                self.thumbnail_url = exercise_data.thumbnail_url
            
            # Determine tracking type from movement type
            self.tracking_type = self._determine_tracking_type(
                exercise_data.movement_type
            )
    
    def _load_user_history(self) -> None:
        """Load user's history with this exercise."""
        self._user_history = db.get_user_exercise_history(
            self.user_id, 
            self.exercise_id
        )
        if self._user_history:
            self.previous_performance = {
                "weight": self._user_history.last_weight,
                "reps": self._user_history.last_reps,
                "duration": self._user_history.last_duration,
                "personal_best": self._user_history.personal_best_weight,
            }
    
    def _generate_prescription(self) -> None:
        """Generate sets, reps, and recommended weight based on user goals and history."""
        goal_config = GOAL_REP_RANGES.get(self.user_goals, GOAL_REP_RANGES["general fitness"])

        self.sets = goal_config["sets"]

        # If the user has history, push toward the top of the rep range incrementally.
        # Otherwise fall back to the full goal range as a starting point.
        if self._user_history and self._user_history.last_reps:
            target = min(self._user_history.last_reps + 1, goal_config["max_reps"])
            self.reps = str(target)
        else:
            self.reps = f"{goal_config['min_reps']}-{goal_config['max_reps']}"

        self.recommended_weight = self._calculate_recommended_weight()
    
    def _determine_tracking_type(self, movement_type: str) -> TrackingType:
        """
        Determine how this exercise should be tracked.
        
        Args:
            movement_type: The movement type from exercise data
            
        Returns:
            Appropriate TrackingType for this exercise
        """
        if movement_type in TIMED_MOVEMENTS:
            if movement_type == "cardio":
                return TrackingType.TIME_DISTANCE
            return TrackingType.TIME
        return TrackingType.WEIGHT_REPS
    
    def _calculate_recommended_weight(self) -> Optional[float]:
        """
        Calculate recommended weight based on user history and goals.
            
        Returns:
            Recommended weight in lbs/kg, or None if no history
        """
        if not self._user_history or not self._user_history.last_weight:
            return None
        
        last_weight = self._user_history.last_weight
        last_reps = self._user_history.last_reps or 0
        goal_config = GOAL_REP_RANGES.get(self.user_goals, GOAL_REP_RANGES["general fitness"])
        min_reps = goal_config["min_reps"]
        max_reps = goal_config["max_reps"]

        if last_reps >= max_reps:
            # Hit the ceiling — time to progress
            adjustment = 1.05
        elif last_reps < min_reps:
            # Fell short of the floor — back off slightly
            adjustment = 0.95
        else:
            # Solidly in range — hold weight and aim for the top
            adjustment = 1.0
        
        return round(last_weight * adjustment, 1)
    
    def generate_for_user(self, user_goals: str) -> None:
        """
        Re-generate prescription if user goals change.
        
        Args:
            user_goals: The user's training goals (e.g., "build muscle")
        """
        self.user_goals = user_goals
        self._generate_prescription()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert exercise to dictionary for API responses or storage."""
        return {
            "exercise_id": self.exercise_id,
            "name": self.name,
            "instructions": self.instructions,
            "sets": self.sets,
            "reps": self.reps,
            "recommended_weight": self.recommended_weight,
            "tracking_type": self.tracking_type.value,
            "previous_performance": self.previous_performance,
            "exercise_tier": self.exercise_tier,
            "thumbnail_url": self.thumbnail_url,
        }