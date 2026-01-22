# Workout Generator

A Python workout generation system that creates personalized workouts based on user goals, experience level, and structured training programs.

## Structure

```
workout_generator/
├── __init__.py      # Package exports
├── generator.py     # Main entry point (generate_workout function)
├── workout.py       # Workout base class and subclasses (Push, Pull, Legs, etc.)
├── exercise.py      # Exercise class with sets/reps/weight recommendations
├── programs.py      # Workout program definitions (1-10)
├── database.py      # Database interface (stub - implement with your DB)
└── examples.py      # Demo/test file
```

## Quick Start

```python
from workout_generator import generate_workout

# User data 
user_data = {
    "_user_id": "user001",
    "name": "Jackson Kelley",
    "experience_level": "advanced",
    "goals": "build muscle",
    "workout_location": "gym",
    "duration": 60,
    "cardio_preference": "yes",
    "days_per_week": 6,
    "program_id": 7,  # Push/Pull/Legs
}

# Generate workout
result = generate_workout("user001", user_data=user_data)
print(result)
```

## Key Concepts

### Program Rotation
Users progress through their program sequentially by **workouts completed**, not calendar days. If a user has a 5-day program but only does 4 workouts one week, they continue from day 5 the next week.

### Exercise Tiers
Workouts follow a structured order:
1. **Pillar exercises** - Foundation movements (squats, bench press, deadlifts)
2. **Accessory exercises** - Supporting movements (lunges, rows)
3. **Isolation exercises** - Targeted work (curls, lateral raises)

### Goal-Based Prescription
Sets and reps adjust based on user goals:
- **Build muscle**: 4 sets × 8-12 reps
- **Build strength**: 5 sets × 4-6 reps
- **Lose weight**: 3 sets × 12-15 reps
- **Improve endurance**: 3 sets × 15-20 reps

### Duration Scaling
Exercise count scales with workout duration:
- 30 min: 4 exercises (1 pillar, 2 accessory, 1 isolation)
- 60 min: 7 exercises (2 pillar, 3 accessory, 2 isolation)
- 90 min: 9 exercises (2 pillar, 4 accessory, 3 isolation)

## Available Programs

| # | Program |
|---|---------|
| 1 | Upper Body → Lower Body |
| 2 | Full Body → Cardio |
| 3 | Full Body → Cardio → Full Body → Cardio |
| 4 | Upper Body → Cardio → Lower Body |
| 5 | Upper Body → Lower Body → Upper Body → Lower Body |
| 6 | Upper Body → Lower Body → Cardio → Upper Body → Lower Body |
| 7 | Push → Pull → Legs |
| 8 | Push → Pull → Legs → Cardio |
| 9 | Push → Pull → Legs → Upper Body → Lower Body |
| 10 | Push → Pull → Legs → Cardio → Upper Body → Lower Body |

## Database Integration

The `database.py` file contains stub implementations. To connect your database:

1. Implement the methods in `DatabaseInterface`
2. Update the `db` singleton or inject your implementation
3. The system will automatically use real data instead of placeholders

### Required Queries
- `get_user(user_id)` - Fetch user profile
- `get_user_workout_count(user_id)` - Count completed workouts
- `get_exercises_by_criteria(...)` - Query exercises by tags, tier, muscle group
- `get_user_exercise_history(user_id, exercise_id)` - Get previous performance

## Features to Implement

- Connect database interface
- Add exercise replacement API endpoint
- Implement workout skip with local caching for undo
- Add weight recommendation algorithm refinement
- Cardio workout generation (currently placeholder)

## Running the Demo

```bash
python -m workout_generator.examples
```
