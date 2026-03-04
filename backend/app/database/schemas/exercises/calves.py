# backend/app/database/schemas/exercises/calves.py
"""
Calves exercise schema.
"""

EXERCISES = [
    {
        "exercise_id": "standing_calf_raise",
        "name": "Standing Calf Raise",
        "instructions": "Rise onto the balls of your feet to squeeze your calves, then lower your heels back down with control.",
        "movement_type": "raise",
        "primary_muscle_group": "calves",
        "secondary_muscle_groups": ["ankles"],
        "equipment": ["bodyweight"],
        "tags": ["lower_body", "calves", "isolation", "raise"],
        "exercise_tier": "isolation",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "seated_calf_raise",
        "name": "Seated Calf Raise",
        "instructions": "Lift your heels up to contract your calves while seated, then lower them back down slowly.",
        "movement_type": "raise",
        "primary_muscle_group": "calves",
        "secondary_muscle_groups": ["ankles"],
        "equipment": ["seated_calf_raise_machine"],
        "tags": ["lower_body", "calves", "machine", "raise"],
        "exercise_tier": "isolation",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "calf_raise_machine",
        "name": "Calf Raise Machine",
        "instructions": "Press through the balls of your feet to raise the weight, then lower back down under control.",
        "movement_type": "raise",
        "primary_muscle_group": "calves",
        "secondary_muscle_groups": ["ankles"],
        "equipment": ["calf_raise_machine"],
        "tags": ["lower_body", "calves", "machine", "isolation"],
        "exercise_tier": "isolation",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "leg_press_calf_raise",
        "name": "Leg Press Calf Raise",
        "instructions": "Place the balls of your feet on the leg press platform and press your heels up, then lower slowly.",
        "movement_type": "raise",
        "primary_muscle_group": "calves",
        "secondary_muscle_groups": ["ankles"],
        "equipment": ["leg_press_machine"],
        "tags": ["lower_body", "calves", "machine", "raise"],
        "exercise_tier": "isolation",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "single_leg_calf_raise",
        "name": "Single-Leg Calf Raise",
        "instructions": "Stand on one foot and rise onto your toes, then lower your heel back down with control.",
        "movement_type": "raise",
        "primary_muscle_group": "calves",
        "secondary_muscle_groups": ["ankles", "core"],
        "equipment": ["bodyweight"],
        "tags": ["lower_body", "calves", "unilateral", "raise"],
        "exercise_tier": "isolation",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "dumbbell_single_leg_calf_raise",
        "name": "Dumbbell Single-Leg Calf Raise",
        "instructions": "Hold a dumbbell and perform a single-leg calf raise by lifting your heel up, then lowering slowly.",
        "movement_type": "raise",
        "primary_muscle_group": "calves",
        "secondary_muscle_groups": ["ankles", "core"],
        "equipment": ["dumbbell"],
        "tags": ["lower_body", "calves", "unilateral", "weighted"],
        "exercise_tier": "isolation",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "smith_machine_calf_raise",
        "name": "Smith Machine Calf Raise",
        "instructions": "Position the bar on your upper back and raise your heels up, then lower them back down slowly.",
        "movement_type": "raise",
        "primary_muscle_group": "calves",
        "secondary_muscle_groups": ["ankles"],
        "equipment": ["smith_machine", "plates"],
        "tags": ["lower_body", "calves", "compound", "raise"],
        "exercise_tier": "isolation",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "barbell_calf_raise",
        "name": "Barbell Calf Raise",
        "instructions": "Hold a barbell on your back and raise onto your toes, then lower your heels with control.",
        "movement_type": "raise",
        "primary_muscle_group": "calves",
        "secondary_muscle_groups": ["ankles"],
        "equipment": ["barbell", "plates"],
        "tags": ["lower_body", "calves", "weighted", "raise"],
        "exercise_tier": "isolation",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "dumbbell_calf_raise",
        "name": "Dumbbell Calf Raise",
        "instructions": "Hold dumbbells at your sides and rise onto your toes, then lower your heels back down slowly.",
        "movement_type": "raise",
        "primary_muscle_group": "calves",
        "secondary_muscle_groups": ["ankles", "forearms"],
        "equipment": ["dumbbell"],
        "tags": ["lower_body", "calves", "weighted", "raise"],
        "exercise_tier": "isolation",
        "thumbnail_url": ""
    },
]
