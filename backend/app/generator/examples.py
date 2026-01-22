"""
Example usage of the workout generator.

This demonstrates how the system works even without a connected database,
using mock user data passed directly to the generator.
"""

from workout_generator import (
    generate_workout,
    WorkoutGenerator,
    WorkoutType,
    WORKOUT_PROGRAMS,
)


def demo_basic_generation():
    """Demonstrate basic workout generation."""
    print("=" * 60)
    print("BASIC WORKOUT GENERATION DEMO")
    print("=" * 60)
    
    # Sample user data (matching the schema from the design doc)
    user_data = {
        "_user_id": "user001",
        "name": "Jackson Kelley",
        "experience_level": "advanced",
        "goals": "build muscle",
        "workout_location": "gym",
        "duration": 60,
        "cardio_preference": "yes",
        "days_per_week": 6,
        "program_id": 7,  # Push, Pull, Legs
    }
    
    # Generate a workout
    result = generate_workout("user001", user_data=user_data)
    
    print(f"\nUser: {user_data['name']}")
    print(f"Program: Push/Pull/Legs (#{user_data['program_id']})")
    print(f"Program Day: {result['program_day']}")
    print(f"Workout Type: {result['workout']['workout_type']}")
    print(f"Duration: {result['workout']['duration']} minutes")
    print(f"Exercise Count: {result['workout']['exercise_count']}")
    print(f"\nIf skipped, next would be: {result['skip_preview']}")
    
    print("\nExercises:")
    print("-" * 40)
    for i, exercise in enumerate(result['workout']['exercises'], 1):
        print(f"  {i}. [{exercise['exercise_tier'].upper()}] {exercise['name']}")
        print(f"     Sets: {exercise['sets']} | Reps: {exercise['reps']}")


def demo_program_rotation():
    """Demonstrate how users progress through their program."""
    print("\n" + "=" * 60)
    print("PROGRAM ROTATION DEMO")
    print("=" * 60)
    
    user_data = {
        "_user_id": "user002",
        "name": "Test User",
        "experience_level": "intermediate",
        "goals": "build muscle",
        "duration": 45,
        "program_id": 7,  # Push, Pull, Legs
    }
    
    print(f"\nProgram 7: Push -> Pull -> Legs")
    print(f"Simulating 5 workout days:\n")
    
    generator = WorkoutGenerator("user002")
    
    for day in range(5):
        # Manually set workout count to simulate progression
        generator._workout_count = day
        result = generator.generate_workout(user_data)
        
        print(f"Day {day + 1}: {result.workout.workout_type.value.upper()} workout")


def demo_all_programs():
    """Show all available programs."""
    print("\n" + "=" * 60)
    print("AVAILABLE WORKOUT PROGRAMS")
    print("=" * 60)
    
    for program_id, workout_types in WORKOUT_PROGRAMS.items():
        types_str = " -> ".join([wt.value for wt in workout_types])
        print(f"\nProgram {program_id}: {types_str}")


def demo_different_goals():
    """Show how goals affect exercise prescription."""
    print("\n" + "=" * 60)
    print("GOAL-BASED EXERCISE PRESCRIPTION")
    print("=" * 60)
    
    goals = ["build muscle", "lose weight", "build strength", "improve endurance"]
    
    for goal in goals:
        user_data = {
            "_user_id": "user003",
            "experience_level": "intermediate",
            "goals": goal,
            "duration": 45,
            "program_id": 1,
        }
        
        result = generate_workout("user003", user_data=user_data)
        first_exercise = result['workout']['exercises'][0]
        
        print(f"\nGoal: {goal}")
        print(f"  -> Sets: {first_exercise['sets']}, Reps: {first_exercise['reps']}")


def demo_workout_structure():
    """Show the structured exercise ordering."""
    print("\n" + "=" * 60)
    print("WORKOUT STRUCTURE (Exercise Tiers)")
    print("=" * 60)
    
    user_data = {
        "_user_id": "user004",
        "experience_level": "advanced",
        "goals": "build muscle",
        "duration": 60,  # Gets more exercises
        "program_id": 7,
    }
    
    result = generate_workout("user004", user_data=user_data)
    
    print("\nExercises are ordered: PILLAR -> ACCESSORY -> ISOLATION")
    print("This structures effort from compound to isolation movements.\n")
    
    current_tier = None
    for exercise in result['workout']['exercises']:
        tier = exercise['exercise_tier']
        if tier != current_tier:
            print(f"\n[{tier.upper()} EXERCISES]")
            current_tier = tier
        print(f"  • {exercise['name']}")


if __name__ == "__main__":
    demo_basic_generation()
    demo_program_rotation()
    demo_all_programs()
    demo_different_goals()
    demo_workout_structure()
    
    print("\n" + "=" * 60)
    print("Demo complete! The skeleton is ready for database integration.")
    print("=" * 60)
