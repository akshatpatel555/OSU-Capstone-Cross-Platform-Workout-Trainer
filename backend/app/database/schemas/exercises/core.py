# backend/app/database/schemas/exercises/core.py

EXERCISES = [
    {
        "exercise_id": "plank",
        "name": "Plank",
        "instructions": "Hold a straight-body position on forearms and toes while bracing your core.",
        "movement_type": "isometric",
        "primary_muscle_group": "core",
        "secondary_muscle_groups": ["shoulders", "glutes"],
        "equipment": ["bodyweight"],
        "tags": ["core", "isometric", "stability", "bodyweight"]
    },
    {
        "exercise_id": "side_plank",
        "name": "Side Plank",
        "instructions": "Hold your body in a straight line on one forearm and the side of your foot while bracing your core.",
        "movement_type": "isometric",
        "primary_muscle_group": "core",
        "secondary_muscle_groups": ["shoulders", "glutes"],
        "equipment": ["bodyweight"],
        "tags": ["core", "isometric", "obliques", "stability"]
    },
    {
        "exercise_id": "crunch",
        "name": "Crunch",
        "instructions": "Curl your upper back off the floor by contracting your abs, then lower back down with control.",
        "movement_type": "flexion",
        "primary_muscle_group": "core",
        "secondary_muscle_groups": [],
        "equipment": ["bodyweight"],
        "tags": ["core", "flexion", "bodyweight", "abs"]
    },
    {
        "exercise_id": "bicycle_crunch",
        "name": "Bicycle Crunch",
        "instructions": "Alternate bringing elbow to opposite knee in a pedaling motion while keeping your core engaged.",
        "movement_type": "rotation",
        "primary_muscle_group": "core",
        "secondary_muscle_groups": ["hip_flexors"],
        "equipment": ["bodyweight"],
        "tags": ["core", "rotation", "obliques", "abs"]
    },
    {
        "exercise_id": "sit_up",
        "name": "Sit-Up",
        "instructions": "Lift your torso from the floor to an upright position, then lower back down under control.",
        "movement_type": "flexion",
        "primary_muscle_group": "core",
        "secondary_muscle_groups": ["hip_flexors"],
        "equipment": ["bodyweight"],
        "tags": ["core", "flexion", "bodyweight", "abs"]
    },
    {
        "exercise_id": "reverse_crunch",
        "name": "Reverse Crunch",
        "instructions": "Curl your hips up off the floor to bring knees toward chest, then lower back down with control.",
        "movement_type": "flexion",
        "primary_muscle_group": "core",
        "secondary_muscle_groups": ["hip_flexors"],
        "equipment": ["bodyweight"],
        "tags": ["core", "lower_abs", "flexion", "bodyweight"]
    },
    {
        "exercise_id": "leg_raise",
        "name": "Leg Raise",
        "instructions": "Raise straight legs up while keeping your core braced, then lower them back down slowly.",
        "movement_type": "flexion",
        "primary_muscle_group": "core",
        "secondary_muscle_groups": ["hip_flexors"],
        "equipment": ["bodyweight"],
        "tags": ["core", "lower_abs", "bodyweight", "abs"]
    },
    {
        "exercise_id": "hanging_knee_raise",
        "name": "Hanging Knee Raise",
        "instructions": "Hang from a bar and lift knees toward your chest, then lower them back down with control.",
        "movement_type": "flexion",
        "primary_muscle_group": "core",
        "secondary_muscle_groups": ["hip_flexors", "forearms"],
        "equipment": ["pull_up_bar"],
        "tags": ["core", "hanging", "lower_abs", "bodyweight"]
    },
    {
        "exercise_id": "hanging_leg_raise",
        "name": "Hanging Leg Raise",
        "instructions": "Hang from a bar and lift straight legs up, then lower them back down slowly.",
        "movement_type": "flexion",
        "primary_muscle_group": "core",
        "secondary_muscle_groups": ["hip_flexors", "forearms"],
        "equipment": ["pull_up_bar"],
        "tags": ["core", "hanging", "advanced", "lower_abs"]
    },
    {
        "exercise_id": "ab_wheel_rollout",
        "name": "Ab Wheel Rollout",
        "instructions": "Roll the wheel forward while keeping your core braced, then pull it back to the start.",
        "movement_type": "anti_extension",
        "primary_muscle_group": "core",
        "secondary_muscle_groups": ["shoulders", "lats"],
        "equipment": ["ab_wheel"],
        "tags": ["core", "anti_extension", "advanced", "abs"]
    },
    {
        "exercise_id": "cable_crunch",
        "name": "Cable Crunch",
        "instructions": "Crunch down by flexing your spine against the cable, then return to the start with control.",
        "movement_type": "flexion",
        "primary_muscle_group": "core",
        "secondary_muscle_groups": [],
        "equipment": ["cable_machine", "rope_attachment"],
        "tags": ["core", "flexion", "cable", "abs"]
    },
    {
        "exercise_id": "cable_woodchop",
        "name": "Cable Woodchop",
        "instructions": "Rotate your torso to pull the cable across your body, then return under control and repeat.",
        "movement_type": "rotation",
        "primary_muscle_group": "core",
        "secondary_muscle_groups": ["shoulders", "hips"],
        "equipment": ["cable_machine", "single_handle"],
        "tags": ["core", "rotation", "cable", "obliques"]
    },
    {
        "exercise_id": "russian_twist",
        "name": "Russian Twist",
        "instructions": "Lean back slightly and rotate side to side while keeping your core braced.",
        "movement_type": "rotation",
        "primary_muscle_group": "core",
        "secondary_muscle_groups": ["hip_flexors"],
        "equipment": ["bodyweight"],
        "tags": ["core", "rotation", "obliques", "abs"]
    },
    {
        "exercise_id": "weighted_russian_twist",
        "name": "Weighted Russian Twist",
        "instructions": "Hold a weight and rotate your torso side to side while keeping your core tight.",
        "movement_type": "rotation",
        "primary_muscle_group": "core",
        "secondary_muscle_groups": ["hip_flexors"],
        "equipment": ["kettlebell"],
        "tags": ["core", "rotation", "obliques", "weighted"]
    },
    {
        "exercise_id": "mountain_climber",
        "name": "Mountain Climber",
        "instructions": "From a plank position, drive knees toward your chest quickly while keeping your hips stable.",
        "movement_type": "dynamic",
        "primary_muscle_group": "core",
        "secondary_muscle_groups": ["shoulders", "hip_flexors", "cardio"],
        "equipment": ["bodyweight"],
        "tags": ["core", "conditioning", "bodyweight", "dynamic"]
    },
    {
        "exercise_id": "decline_crunch",
        "name": "Decline Crunch",
        "instructions": "Perform crunches on a decline bench by curling your torso upward, then lowering back down with control.",
        "movement_type": "flexion",
        "primary_muscle_group": "core",
        "secondary_muscle_groups": ["hip_flexors"],
        "equipment": ["decline_bench"],
        "tags": ["core", "flexion", "abs", "decline_bench"]
    },
    {
    "exercise_id": "decline_russian_twist",
    "name": "Decline Russian Twist",
    "instructions": "Sit on a decline bench and rotate your torso side to side while keeping your core braced.",
    "movement_type": "rotation",
    "primary_muscle_group": "core",
    "secondary_muscle_groups": ["hip_flexors"],
    "equipment": ["decline_bench"],
    "tags": ["core", "rotation", "obliques", "decline_bench"]
}

]
