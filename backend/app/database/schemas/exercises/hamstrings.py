# backend/app/database/schemas/exercises/hamstrings.py
"""
Hamstrings exercise schema.
"""
EXERCISES = [
    {
        "exercise_id": "romanian_deadlift",
        "name": "Romanian Deadlift",
        "instructions": "Hinge at the hips to lower the bar along your legs, then stand tall by driving your hips forward.",
        "movement_type": "hinge",
        "primary_muscle_group": "hamstrings",
        "secondary_muscle_groups": ["glutes", "back", "core"],
        "equipment": ["barbell", "plates"],
        "tags": ["lower_body", "hinge", "compound", "posterior_chain"],
        "exercise_tier": "pillar",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "dumbbell_romanian_deadlift",
        "name": "Dumbbell Romanian Deadlift",
        "instructions": "Hinge at the hips to lower the dumbbells along your legs, then stand back up by squeezing glutes.",
        "movement_type": "hinge",
        "primary_muscle_group": "hamstrings",
        "secondary_muscle_groups": ["glutes", "back", "core"],
        "equipment": ["dumbbell"],
        "tags": ["lower_body", "hinge", "compound", "posterior_chain"],
        "exercise_tier": "pillar",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "single_leg_romanian_deadlift",
        "name": "Single-Leg Romanian Deadlift",
        "instructions": "Hinge on one leg while reaching the weight toward the floor, then return to standing with control.",
        "movement_type": "hinge",
        "primary_muscle_group": "hamstrings",
        "secondary_muscle_groups": ["glutes", "core", "calves"],
        "equipment": ["dumbbell"],
        "tags": ["lower_body", "hinge", "unilateral", "posterior_chain"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "barbell_deadlift",
        "name": "Barbell Deadlift",
        "instructions": "Lift the barbell from the floor to standing by extending hips and knees, then lower it back down with control.",
        "movement_type": "hinge",
        "primary_muscle_group": "hamstrings",
        "secondary_muscle_groups": ["glutes", "back", "core", "quads", "forearms"],
        "equipment": ["barbell", "plates"],
        "tags": ["full_body", "hinge", "compound", "posterior_chain"],
        "exercise_tier": "pillar",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "sumo_deadlift",
        "name": "Sumo Deadlift",
        "instructions": "Use a wide stance to lift the bar from the floor to standing, then lower it back down under control.",
        "movement_type": "hinge",
        "primary_muscle_group": "hamstrings",
        "secondary_muscle_groups": ["glutes", "quads", "back", "core"],
        "equipment": ["barbell", "plates"],
        "tags": ["lower_body", "hinge", "compound", "posterior_chain"],
        "exercise_tier": "pillar",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "good_morning",
        "name": "Good Morning",
        "instructions": "With a bar on your upper back, hinge at the hips until your torso leans forward, then return to standing.",
        "movement_type": "hinge",
        "primary_muscle_group": "hamstrings",
        "secondary_muscle_groups": ["glutes", "back", "core"],
        "equipment": ["barbell", "plates"],
        "tags": ["lower_body", "hinge", "compound", "posterior_chain"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "hip_thrust",
        "name": "Hip Thrust",
        "instructions": "Drive your hips upward to squeeze glutes at the top, then lower back down with control.",
        "movement_type": "thrust",
        "primary_muscle_group": "hamstrings",
        "secondary_muscle_groups": ["glutes", "core"],
        "equipment": ["barbell", "bench", "plates"],
        "tags": ["lower_body", "glutes", "posterior_chain", "compound"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "glute_bridge",
        "name": "Glute Bridge",
        "instructions": "Press through your heels to lift hips off the floor, then lower back down with control.",
        "movement_type": "thrust",
        "primary_muscle_group": "hamstrings",
        "secondary_muscle_groups": ["glutes", "core"],
        "equipment": ["bodyweight"],
        "tags": ["lower_body", "posterior_chain", "bodyweight", "hamstrings"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "lying_leg_curl",
        "name": "Lying Leg Curl",
        "instructions": "Curl your heels toward your glutes on the machine, then return to straight legs with control.",
        "movement_type": "curl",
        "primary_muscle_group": "hamstrings",
        "secondary_muscle_groups": ["calves"],
        "equipment": ["lying_leg_curl_machine"],
        "tags": ["lower_body", "curl", "machine", "hamstrings"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "seated_leg_curl",
        "name": "Seated Leg Curl",
        "instructions": "Curl the pad down by bending your knees, then return to the start position with control.",
        "movement_type": "curl",
        "primary_muscle_group": "hamstrings",
        "secondary_muscle_groups": ["calves"],
        "equipment": ["seated_leg_curl_machine"],
        "tags": ["lower_body", "curl", "machine", "hamstrings"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "standing_leg_curl",
        "name": "Standing Leg Curl",
        "instructions": "Curl your heel up toward your glute on the machine, then lower it back down with control.",
        "movement_type": "curl",
        "primary_muscle_group": "hamstrings",
        "secondary_muscle_groups": ["calves"],
        "equipment": ["standing_leg_curl_machine"],
        "tags": ["lower_body", "curl", "machine", "hamstrings"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "kettlebell_swing",
        "name": "Kettlebell Swing",
        "instructions": "Hinge and swing the kettlebell to chest height using hip drive, then let it return between your legs.",
        "movement_type": "hinge",
        "primary_muscle_group": "hamstrings",
        "secondary_muscle_groups": ["glutes", "back", "core", "shoulders"],
        "equipment": ["kettlebell"],
        "tags": ["full_body", "hinge", "power", "posterior_chain"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "cable_pull_through",
        "name": "Cable Pull-Through",
        "instructions": "Hinge forward to let the rope pass between your legs, then stand tall by driving hips forward.",
        "movement_type": "hinge",
        "primary_muscle_group": "hamstrings",
        "secondary_muscle_groups": ["glutes", "core"],
        "equipment": ["cable_machine", "rope_attachment"],
        "tags": ["lower_body", "hinge", "cable", "posterior_chain"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "back_extension",
        "name": "Back Extension",
        "instructions": "Hinge at the hips to lower your torso, then extend back up by squeezing glutes and hamstrings.",
        "movement_type": "hinge",
        "primary_muscle_group": "hamstrings",
        "secondary_muscle_groups": ["glutes", "back", "core"],
        "equipment": ["back_extension_bench"],
        "tags": ["lower_body", "posterior_chain", "hinge", "hamstrings"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },

]
