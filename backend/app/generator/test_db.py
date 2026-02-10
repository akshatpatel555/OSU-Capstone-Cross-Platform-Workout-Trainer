"""
Test script to verify workout generation with real database.
"""

import sys
sys.path.insert(0, '.')

from backend.app.generator.database import db
from backend.app.generator.generator import generate_workout

print("=" * 60)
print("WORKOUT GENERATION TEST")
print("=" * 60)

# Use a fake but valid ObjectId format (24 hex characters)
# This won't match a real user, but won't crash on ObjectId conversion
FAKE_USER_ID = "000000000000000000000001"

test_user_data = {
    "user_id": FAKE_USER_ID,
    "name": "Test User",
    "experience_level": "intermediate",
    "goal": "Build muscle",
    "workout_duration_minutes": 60,
    "include_cardio": True,
    "workout_days_per_week": 4,
    "program_id": 7,  # PPL
}

print(f"\nGenerating Push workout (Program 7, Day 1)...")
print(f"Duration: 60 min | Goal: Build muscle\n")

try:
    result = generate_workout(FAKE_USER_ID, user_data=test_user_data)
    
    print(f"✓ Generated: {result['workout']['workout_type'].upper()} workout")
    print(f"  Program Day: {result['program_day']}")
    print(f"  Total Exercises: {result['workout']['exercise_count']}")
    print(f"  Skip Preview: {result['skip_preview']}")
    
    print("\nExercises:")
    print("-" * 50)
    for i, ex in enumerate(result['workout']['exercises'], 1):
        tier = ex['exercise_tier'].upper() if ex['exercise_tier'] else "UNSET"
        print(f"  {i}. [{tier}] {ex['name']}")
        print(f"      Sets: {ex['sets']} | Reps: {ex['reps']}")
    
    print("\n✓ Workout generation working!")
    
except Exception as e:
    print(f"✗ Failed: {e}")
    import traceback
    traceback.print_exc()

# Test different workout types
print("\n" + "=" * 60)
print("TESTING ALL WORKOUT TYPES")
print("=" * 60)

from backend.app.generator.programs import WorkoutType

for wtype in [WorkoutType.PUSH, WorkoutType.PULL, WorkoutType.LEGS, 
              WorkoutType.UPPER_BODY, WorkoutType.FULL_BODY]:
    test_user_data["program_id"] = 7  # Reset
    
    # Manually set program day to get different workout types
    from backend.app.generator.generator import WorkoutGenerator
    gen = WorkoutGenerator(FAKE_USER_ID)
    
    # Map workout type to program day for PPL (program 7)
    day_map = {
        WorkoutType.PUSH: 0,
        WorkoutType.PULL: 1, 
        WorkoutType.LEGS: 2,
    }
    
    if wtype in day_map:
        gen._workout_count = day_map[wtype]
        result = gen.generate_workout(test_user_data)
        exercises = result.workout.exercises
        print(f"\n{wtype.value.upper()}: {len(exercises)} exercises")
        for ex in exercises[:3]:  # Show first 3
            print(f"   - {ex.name}")

print("\n" + "=" * 60)
print("ALL TESTS COMPLETE")
print("=" * 60)