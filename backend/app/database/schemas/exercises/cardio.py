# backend/app/database/schemas/exercises/cardio.py
"""
Cardio exercise schema.
"""

EXERCISES = [
    {
        "exercise_id": "treadmill_walk",
        "name": "Treadmill Walk",
        "instructions": "Walk at a steady pace on a treadmill for the desired duration.",
        "movement_type": "walk",
        "primary_muscle_group": "cardio",
        "secondary_muscle_groups": ["calves", "quads", "hamstrings", "glutes"],
        "equipment": ["treadmill"],
        "tags": ["cardio", "steady_state", "low_impact", "endurance"]
    },
    {
        "exercise_id": "treadmill_jog",
        "name": "Treadmill Jog",
        "instructions": "Jog at a comfortable pace on a treadmill for the desired duration.",
        "movement_type": "run",
        "primary_muscle_group": "cardio",
        "secondary_muscle_groups": ["calves", "quads", "hamstrings", "glutes"],
        "equipment": ["treadmill"],
        "tags": ["cardio", "steady_state", "endurance", "run"]
    },
    {
        "exercise_id": "treadmill_run",
        "name": "Treadmill Run",
        "instructions": "Run at a steady or challenging pace on a treadmill for the desired duration.",
        "movement_type": "run",
        "primary_muscle_group": "cardio",
        "secondary_muscle_groups": ["calves", "quads", "hamstrings", "glutes"],
        "equipment": ["treadmill"],
        "tags": ["cardio", "endurance", "run", "steady_state"]
    },
    {
        "exercise_id": "incline_treadmill_walk",
        "name": "Incline Treadmill Walk",
        "instructions": "Walk on an incline treadmill to increase intensity while maintaining a steady pace.",
        "movement_type": "walk",
        "primary_muscle_group": "cardio",
        "secondary_muscle_groups": ["glutes", "calves", "hamstrings", "quads"],
        "equipment": ["treadmill"],
        "tags": ["cardio", "incline", "low_impact", "endurance"]
    },
    {
        "exercise_id": "stationary_bike",
        "name": "Stationary Bike",
        "instructions": "Pedal at a steady pace on a stationary bike for the desired duration.",
        "movement_type": "cycle",
        "primary_muscle_group": "cardio",
        "secondary_muscle_groups": ["quads", "hamstrings", "glutes", "calves"],
        "equipment": ["stationary_bike"],
        "tags": ["cardio", "low_impact", "steady_state", "endurance"]
    },
    {
        "exercise_id": "spin_bike_intervals",
        "name": "Spin Bike Intervals",
        "instructions": "Alternate hard efforts and easy pedaling on a spin bike for timed intervals.",
        "movement_type": "cycle",
        "primary_muscle_group": "cardio",
        "secondary_muscle_groups": ["quads", "hamstrings", "glutes", "calves"],
        "equipment": ["spin_bike"],
        "tags": ["cardio", "hiit", "intervals", "cycle"]
    },
    {
        "exercise_id": "rowing_machine",
        "name": "Rowing Machine",
        "instructions": "Row with a smooth drive and recovery cycle on a rowing machine for the desired duration.",
        "movement_type": "row",
        "primary_muscle_group": "cardio",
        "secondary_muscle_groups": ["back", "core", "glutes", "hamstrings", "shoulders"],
        "equipment": ["rowing_machine"],
        "tags": ["cardio", "full_body", "endurance", "low_impact"]
    },
    {
        "exercise_id": "elliptical",
        "name": "Elliptical",
        "instructions": "Move at a steady pace on an elliptical machine for the desired duration.",
        "movement_type": "stride",
        "primary_muscle_group": "cardio",
        "secondary_muscle_groups": ["quads", "hamstrings", "glutes", "calves"],
        "equipment": ["elliptical"],
        "tags": ["cardio", "low_impact", "steady_state", "endurance"]
    },
    {
        "exercise_id": "stair_climber",
        "name": "Stair Climber",
        "instructions": "Climb at a steady pace on a stair climber for the desired duration.",
        "movement_type": "climb",
        "primary_muscle_group": "cardio",
        "secondary_muscle_groups": ["glutes", "quads", "calves", "hamstrings"],
        "equipment": ["stair_climber"],
        "tags": ["cardio", "endurance", "low_impact", "glutes"]
    },
    {
        "exercise_id": "jump_rope",
        "name": "Jump Rope",
        "instructions": "Jump continuously on the balls of your feet while turning the rope to maintain rhythm.",
        "movement_type": "jump",
        "primary_muscle_group": "cardio",
        "secondary_muscle_groups": ["calves", "shoulders", "core"],
        "equipment": ["jump_rope"],
        "tags": ["cardio", "conditioning", "plyometric", "coordination"]
    },
    {
        "exercise_id": "high_knees",
        "name": "High Knees",
        "instructions": "Run in place while driving knees up quickly to maintain a fast cadence.",
        "movement_type": "run",
        "primary_muscle_group": "cardio",
        "secondary_muscle_groups": ["core", "hip_flexors", "calves"],
        "equipment": ["bodyweight"],
        "tags": ["cardio", "hiit", "bodyweight", "conditioning"]
    },
    {
        "exercise_id": "burpees",
        "name": "Burpees",
        "instructions": "Drop to the floor, kick feet back, return to standing, and jump to complete each rep.",
        "movement_type": "full_body",
        "primary_muscle_group": "cardio",
        "secondary_muscle_groups": ["chest", "triceps", "core", "quads", "glutes"],
        "equipment": ["bodyweight"],
        "tags": ["cardio", "hiit", "full_body", "conditioning"]
    },
    {
        "exercise_id": "mountain_climbers",
        "name": "Mountain Climbers",
        "instructions": "From a plank position, drive knees toward your chest quickly while keeping hips stable.",
        "movement_type": "dynamic",
        "primary_muscle_group": "cardio",
        "secondary_muscle_groups": ["core", "shoulders", "hip_flexors"],
        "equipment": ["bodyweight"],
        "tags": ["cardio", "hiit", "core", "conditioning"]
    },
    {
        "exercise_id": "jumping_jacks",
        "name": "Jumping Jacks",
        "instructions": "Jump feet out while raising arms overhead, then jump back in and repeat at a steady pace.",
        "movement_type": "jump",
        "primary_muscle_group": "cardio",
        "secondary_muscle_groups": ["calves", "shoulders"],
        "equipment": ["bodyweight"],
        "tags": ["cardio", "warmup", "conditioning", "bodyweight"]
    },
    {
        "exercise_id": "swimming",
        "name": "Swimming",
        "instructions": "Swim continuously using your preferred stroke for the desired duration or distance.",
        "movement_type": "swim",
        "primary_muscle_group": "cardio",
        "secondary_muscle_groups": ["shoulders", "back", "core", "glutes"],
        "equipment": ["pool"],
        "tags": ["cardio", "full_body", "low_impact", "endurance"]
    },
    {
        "exercise_id": "sled_push",
        "name": "Sled Push",
        "instructions": "Drive the sled forward with powerful steps while maintaining a strong body position.",
        "movement_type": "push",
        "primary_muscle_group": "cardio",
        "secondary_muscle_groups": ["quads", "glutes", "calves", "core"],
        "equipment": ["sled", "plates"],
        "tags": ["cardio", "conditioning", "strength", "lower_body"]
    }
]