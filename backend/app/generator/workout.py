"""
Workout classes for generating structured workout sessions.

The Workout base class provides the blueprint for all workout types.
Subclasses implement specific muscle group targeting and exercise selection.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import random

from .exercise import Exercise
from .database import db, ExerciseData
from .programs import WorkoutType


# Exercise count based on workout duration (in minutes)
DURATION_EXERCISE_COUNT = {
    30: {"pillar": 1, "accessory": 2, "isolation": 1},
    45: {"pillar": 2, "accessory": 2, "isolation": 2},
    60: {"pillar": 2, "accessory": 3, "isolation": 2},
    75: {"pillar": 2, "accessory": 3, "isolation": 3},
    90: {"pillar": 2, "accessory": 4, "isolation": 3},
}


def get_exercise_counts(duration: int) -> Dict[str, int]:
    """
    Get the number of exercises per tier based on workout duration.
    
    Args:
        duration: Workout duration in minutes
        
    Returns:
        Dict with counts for each exercise tier
    """
    # Find the closest duration bracket
    brackets = sorted(DURATION_EXERCISE_COUNT.keys())
    for bracket in brackets:
        if duration <= bracket:
            return DURATION_EXERCISE_COUNT[bracket]
    return DURATION_EXERCISE_COUNT[brackets[-1]]


@dataclass
class Workout(ABC):
    """
    Abstract base class for all workout types.
    
    Attributes:
        user_id: The user this workout is for
        experience_level: User's experience (beginner, intermediate, advanced)
        goals: User's training goals
        duration: Target workout duration in minutes
        workout_type: The type of workout (push, pull, etc.)
        exercises: List of Exercise objects for this workout
    """
    user_id: str
    experience_level: str
    goals: str
    duration: int
    workout_type: WorkoutType
    exercises: List[Exercise] = field(default_factory=list)
    
    def __post_init__(self):
        """Generate the workout after initialization."""
        self.generate()
    
    def generate(self) -> None:
        """
        Generate the complete workout.
        
        Exercises are added in order: pillar -> accessory -> isolation
        to structure effort and focus appropriately.
        """
        self.exercises = []
        counts = get_exercise_counts(self.duration)
        
        # Add exercises in structured order
        self._add_pillar_exercises(counts["pillar"])
        self._add_accessory_exercises(counts["accessory"])
        self._add_isolation_exercises(counts["isolation"])
    
    @abstractmethod
    def _get_target_muscle_groups(self) -> List[str]:
        """
        Return the muscle groups targeted by this workout type.
        
        Must be implemented by subclasses.
        """
        pass
    
    @abstractmethod
    def _get_target_tags(self) -> List[str]:
        """
        Return the tags to filter exercises for this workout type.
        
        Must be implemented by subclasses.
        """
        pass
    
    def _query_exercises(
        self, 
        tier: str, 
        muscle_groups: Optional[List[str]] = None
    ) -> List[ExerciseData]:
        """
        Query exercises from the database.
        
        Args:
            tier: Exercise tier (pillar, accessory, isolation)
            muscle_groups: Optional specific muscle groups to target
            
        Returns:
            List of matching exercises
        """
        try:
            return db.get_exercises_by_criteria(
                tags=self._get_target_tags(),
                exercise_tier=tier,
                experience_level=self.experience_level,
            )
        except NotImplementedError:
            # Database not connected - return empty list
            return []
    
    def _select_random_exercise(
        self, 
        tier: str,
        muscle_group: Optional[str] = None
    ) -> Optional[Exercise]:
        """
        Select a random exercise matching criteria.
        
        Args:
            tier: Exercise tier to select from
            muscle_group: Optional specific muscle group
            
        Returns:
            Exercise object or None if no matching exercises
        """
        available = self._query_exercises(tier, [muscle_group] if muscle_group else None)
        
        if not available:
            # Return placeholder when DB not ready
            return self._create_placeholder_exercise(tier, muscle_group)
        
        selected = random.choice(available)
        exercise = Exercise(
            exercise_id=selected.exercise_id,
            user_id=self.user_id,
            name=selected.name,
            instructions=selected.instructions,
            exercise_tier=tier,
            thumbnail_url=selected.thumbnail_url,
        )
        exercise.generate_for_user(self.goals)
        return exercise
    
    def _create_placeholder_exercise(
        self, 
        tier: str, 
        muscle_group: Optional[str] = None
    ) -> Exercise:
        """
        Create a placeholder exercise when database is not available.
        
        Args:
            tier: Exercise tier
            muscle_group: Target muscle group
            
        Returns:
            Placeholder Exercise object
        """
        placeholder_id = f"placeholder_{tier}_{muscle_group or 'general'}"
        exercise = Exercise(
            exercise_id=placeholder_id,
            user_id=self.user_id,
            name=f"[{tier.title()}] {muscle_group or 'Exercise'}",
            instructions="Placeholder - connect database to populate",
            exercise_tier=tier,
        )
        exercise.generate_for_user(self.goals)
        return exercise
    
    def _add_pillar_exercises(self, count: int) -> None:
        """Add pillar (foundation) exercises to the workout."""
        muscle_groups = self._get_target_muscle_groups()
        for i in range(count):
            muscle = muscle_groups[i % len(muscle_groups)] if muscle_groups else None
            exercise = self._select_random_exercise("pillar", muscle)
            if exercise:
                self.exercises.append(exercise)
    
    def _add_accessory_exercises(self, count: int) -> None:
        """Add accessory (supporting) exercises to the workout."""
        muscle_groups = self._get_target_muscle_groups()
        for i in range(count):
            muscle = muscle_groups[i % len(muscle_groups)] if muscle_groups else None
            exercise = self._select_random_exercise("accessory", muscle)
            if exercise:
                self.exercises.append(exercise)
    
    def _add_isolation_exercises(self, count: int) -> None:
        """Add isolation (targeted) exercises to the workout."""
        muscle_groups = self._get_target_muscle_groups()
        for i in range(count):
            muscle = muscle_groups[i % len(muscle_groups)] if muscle_groups else None
            exercise = self._select_random_exercise("isolation", muscle)
            if exercise:
                self.exercises.append(exercise)
    
    def replace_exercise(self, index: int, new_exercise_id: str) -> bool:
        """
        Replace an exercise at the given index.
        
        Args:
            index: Index of exercise to replace
            new_exercise_id: ID of the replacement exercise
            
        Returns:
            True if replacement successful, False otherwise
        """
        if index < 0 or index >= len(self.exercises):
            return False
        
        old_exercise = self.exercises[index]
        new_exercise = Exercise(
            exercise_id=new_exercise_id,
            user_id=self.user_id,
            exercise_tier=old_exercise.exercise_tier,
        )
        new_exercise.generate_for_user(self.goals)
        self.exercises[index] = new_exercise
        return True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert workout to dictionary for API responses or storage."""
        return {
            "user_id": self.user_id,
            "workout_type": self.workout_type.value,
            "duration": self.duration,
            "experience_level": self.experience_level,
            "goals": self.goals,
            "exercises": [ex.to_dict() for ex in self.exercises],
            "exercise_count": len(self.exercises),
        }


class PushWorkout(Workout):
    """Push day workout targeting chest, shoulders, and triceps."""
    
    def __post_init__(self):
        self.workout_type = WorkoutType.PUSH
        super().__post_init__()
    
    def _get_target_muscle_groups(self) -> List[str]:
        return ["chest", "shoulders", "triceps"]
    
    def _get_target_tags(self) -> List[str]:
        return ["push", "upper_body"]


class PullWorkout(Workout):
    """Pull day workout targeting back and biceps."""
    
    def __post_init__(self):
        self.workout_type = WorkoutType.PULL
        super().__post_init__()
    
    def _get_target_muscle_groups(self) -> List[str]:
        return ["back", "biceps", "rear_delts"]
    
    def _get_target_tags(self) -> List[str]:
        return ["pull", "upper_body"]


class LegsWorkout(Workout):
    """Leg day workout targeting quads, hamstrings, glutes, and calves."""
    
    def __post_init__(self):
        self.workout_type = WorkoutType.LEGS
        super().__post_init__()
    
    def _get_target_muscle_groups(self) -> List[str]:
        return ["quads", "hamstrings", "glutes", "calves"]
    
    def _get_target_tags(self) -> List[str]:
        return ["legs", "lower_body"]


class UpperBodyWorkout(Workout):
    """Upper body workout combining push and pull movements."""
    
    def __post_init__(self):
        self.workout_type = WorkoutType.UPPER_BODY
        super().__post_init__()
    
    def _get_target_muscle_groups(self) -> List[str]:
        return ["chest", "back", "shoulders", "biceps", "triceps"]
    
    def _get_target_tags(self) -> List[str]:
        return ["upper_body"]


class LowerBodyWorkout(Workout):
    """Lower body workout for legs and glutes."""
    
    def __post_init__(self):
        self.workout_type = WorkoutType.LOWER_BODY
        super().__post_init__()
    
    def _get_target_muscle_groups(self) -> List[str]:
        return ["quads", "hamstrings", "glutes", "calves"]
    
    def _get_target_tags(self) -> List[str]:
        return ["lower_body", "legs"]


class FullBodyWorkout(Workout):
    """Full body workout hitting all major muscle groups."""
    
    def __post_init__(self):
        self.workout_type = WorkoutType.FULL_BODY
        super().__post_init__()
    
    def _get_target_muscle_groups(self) -> List[str]:
        return ["chest", "back", "shoulders", "quads", "hamstrings", "core"]
    
    def _get_target_tags(self) -> List[str]:
        return ["compound", "full_body"]


class CardioWorkout(Workout):
    """Cardio-focused workout session."""
    
    def __post_init__(self):
        self.workout_type = WorkoutType.CARDIO
        super().__post_init__()
    
    def _get_target_muscle_groups(self) -> List[str]:
        return ["cardio"]
    
    def _get_target_tags(self) -> List[str]:
        return ["cardio"]
    
    def generate(self) -> None:
        """
        Override generate for cardio workouts.
        
        Cardio workouts have different structure than weight training.
        """
        self.exercises = []
        # Cardio workouts are structured differently
        # Could include: warm-up, main cardio, cool-down
        # Or intervals, steady-state, etc.
        self._add_cardio_exercises()
    
    def _add_cardio_exercises(self) -> None:
        """Add cardio-specific exercises."""
        # Placeholder implementation
        exercise = self._create_placeholder_exercise("cardio", "cardio")
        self.exercises.append(exercise)


# Factory mapping for creating workouts
WORKOUT_CLASS_MAP = {
    WorkoutType.PUSH: PushWorkout,
    WorkoutType.PULL: PullWorkout,
    WorkoutType.LEGS: LegsWorkout,
    WorkoutType.UPPER_BODY: UpperBodyWorkout,
    WorkoutType.LOWER_BODY: LowerBodyWorkout,
    WorkoutType.FULL_BODY: FullBodyWorkout,
    WorkoutType.CARDIO: CardioWorkout,
}


def create_workout(
    workout_type: WorkoutType,
    user_id: str,
    experience_level: str,
    goals: str,
    duration: int,
) -> Workout:
    """
    Factory function to create the appropriate workout class.
    
    Args:
        workout_type: The type of workout to create
        user_id: The user's ID
        experience_level: User's experience level
        goals: User's training goals
        duration: Target duration in minutes
        
    Returns:
        Appropriate Workout subclass instance
    """
    workout_class = WORKOUT_CLASS_MAP.get(workout_type)
    if not workout_class:
        raise ValueError(f"Unknown workout type: {workout_type}")
    
    return workout_class(
        user_id=user_id,
        experience_level=experience_level,
        goals=goals,
        duration=duration,
        workout_type=workout_type,
    )
