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
    """Get the number of exercises per tier based on workout duration."""
    if duration is None:
        duration = 60  # Default to 60 minutes if None
    
    brackets = sorted(DURATION_EXERCISE_COUNT.keys())
    for bracket in brackets:
        if duration <= bracket:
            return DURATION_EXERCISE_COUNT[bracket]
    return DURATION_EXERCISE_COUNT[brackets[-1]]


@dataclass
class Workout(ABC):
    """Abstract base class for all workout types."""
    user_id: str
    experience_level: str
    goals: str
    duration: int
    workout_type: WorkoutType
    exercises: List[Exercise] = field(default_factory=list)
    
    def __post_init__(self):
        self._selected_exercise_ids: set = set()
        self.generate()
    
    def generate(self) -> None:
        """Generate the complete workout."""
        self.exercises = []
        self._selected_exercise_ids = set()
        counts = get_exercise_counts(self.duration)
        
        self._add_exercises_by_tier("pillar", counts["pillar"])
        self._add_exercises_by_tier("accessory", counts["accessory"])
        self._add_exercises_by_tier("isolation", counts["isolation"])
    
    @abstractmethod
    def _get_target_muscle_groups(self) -> List[str]:
        """Return the muscle groups targeted by this workout type."""
        pass
    
    def _add_exercises_by_tier(self, tier: str, count: int) -> None:
        """Add exercises of a specific tier, cycling through muscle groups."""
        muscle_groups = self._get_target_muscle_groups()
        
        for i in range(count):
            # Cycle through muscle groups
            muscle = muscle_groups[i % len(muscle_groups)]
            
            # Simple query: just muscle group + tier
            available = db.get_exercises_by_criteria(
                muscle_group=muscle,
                exercise_tier=tier,
            )
            
            # Filter out already selected
            available = [ex for ex in available if ex.exercise_id not in self._selected_exercise_ids]
            
            if not available:
                # Try other muscle groups in this workout if primary is exhausted
                for alt_muscle in muscle_groups:
                    if alt_muscle != muscle:
                        available = db.get_exercises_by_criteria(
                            muscle_group=alt_muscle,
                            exercise_tier=tier,
                        )
                        available = [ex for ex in available if ex.exercise_id not in self._selected_exercise_ids]
                        if available:
                            break
            
            if available:
                selected = random.choice(available)
                self._selected_exercise_ids.add(selected.exercise_id)
                
                exercise = Exercise(
                    exercise_id=selected.exercise_id,
                    user_id=self.user_id,
                    user_goals=self.goals,
                    name=selected.name,
                    instructions=selected.instructions,
                    exercise_tier=tier,
                    thumbnail_url=selected.thumbnail_url,
                )
                self.exercises.append(exercise)
    
    def replace_exercise(self, index: int, new_exercise_id: str) -> bool:
        """Replace an exercise at the given index."""
        if index < 0 or index >= len(self.exercises):
            return False
        
        old_exercise = self.exercises[index]
        new_exercise = Exercise(
            exercise_id=new_exercise_id,
            user_id=self.user_id,
            user_goals=self.goals,
            exercise_tier=old_exercise.exercise_tier,
        )
        self.exercises[index] = new_exercise
        return True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert workout to dictionary for API responses."""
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
    """Push day: chest, shoulders, triceps."""
    
    def __post_init__(self):
        self.workout_type = WorkoutType.PUSH
        self._selected_exercise_ids: set = set()
        super().__post_init__()
    
    def _get_target_muscle_groups(self) -> List[str]:
        return ["chest", "shoulders", "triceps"]


class PullWorkout(Workout):
    """Pull day: back, biceps."""
    
    def __post_init__(self):
        self.workout_type = WorkoutType.PULL
        self._selected_exercise_ids: set = set()
        super().__post_init__()
    
    def _get_target_muscle_groups(self) -> List[str]:
        return ["back", "biceps"]


class LegsWorkout(Workout):
    """Leg day: quads, hamstrings, calves."""
    
    def __post_init__(self):
        self.workout_type = WorkoutType.LEGS
        self._selected_exercise_ids: set = set()
        super().__post_init__()
    
    def _get_target_muscle_groups(self) -> List[str]:
        return ["quads", "hamstrings", "calves"]


class UpperBodyWorkout(Workout):
    """Upper body: chest, back, shoulders, biceps, triceps."""
    
    def __post_init__(self):
        self.workout_type = WorkoutType.UPPER_BODY
        self._selected_exercise_ids: set = set()
        super().__post_init__()
    
    def _get_target_muscle_groups(self) -> List[str]:
        return ["chest", "back", "shoulders", "biceps", "triceps"]


class LowerBodyWorkout(Workout):
    """Lower body: quads, hamstrings, calves."""
    
    def __post_init__(self):
        self.workout_type = WorkoutType.LOWER_BODY
        self._selected_exercise_ids: set = set()
        super().__post_init__()
    
    def _get_target_muscle_groups(self) -> List[str]:
        return ["quads", "hamstrings", "calves"]


class FullBodyWorkout(Workout):
    """Full body: major muscle groups."""
    
    def __post_init__(self):
        self.workout_type = WorkoutType.FULL_BODY
        self._selected_exercise_ids: set = set()
        super().__post_init__()
    
    def _get_target_muscle_groups(self) -> List[str]:
        return ["chest", "back", "shoulders", "quads", "hamstrings", "core"]


class CardioWorkout(Workout):
    """Cardio workout."""
    
    def __post_init__(self):
        self.workout_type = WorkoutType.CARDIO
        self._selected_exercise_ids: set = set()
        super().__post_init__()
    
    def _get_target_muscle_groups(self) -> List[str]:
        return ["cardio"]
    
    def generate(self) -> None:
        """Cardio has different structure."""
        self.exercises = []
        self._selected_exercise_ids = set()
        
        # 2-4 cardio exercises based on duration
        count = min(4, max(2, self.duration // 20))
        
        available = db.get_exercises_by_criteria(muscle_group="cardio")
        
        for _ in range(count):
            remaining = [ex for ex in available if ex.exercise_id not in self._selected_exercise_ids]
            if remaining:
                selected = random.choice(remaining)
                self._selected_exercise_ids.add(selected.exercise_id)
                
                exercise = Exercise(
                    exercise_id=selected.exercise_id,
                    user_id=self.user_id,
                    user_goals=self.goals,
                    name=selected.name,
                    instructions=selected.instructions,
                    exercise_tier="cardio",
                    thumbnail_url=selected.thumbnail_url,
                )
                self.exercises.append(exercise)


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
    """Factory function to create the appropriate workout class."""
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