# backend/app/database/schemas/exercises/quads.py
"""
Quad exercise schema.
"""

EXERCISES = [
    {
        "exercise_id": "back_squat",
        "name": "Back Squat",
        "instructions": "Squat down by bending hips and knees until depth is reached, then stand back up by driving through your feet.",
        "movement_type": "squat",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": ["glutes", "hamstrings", "core", "back"],
        "equipment": ["barbell", "plates", "power_rack"],
        "tags": ["lower_body", "squat", "compound", "quads"],
        "exercise_tier": "pillar",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "front_squat",
        "name": "Front Squat",
        "instructions": "Hold the bar in the front rack position, squat down under control, then stand back up by driving through the floor.",
        "movement_type": "squat",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": ["glutes", "hamstrings", "core", "upper_back"],
        "equipment": ["barbell", "plates", "power_rack"],
        "tags": ["lower_body", "squat", "compound", "quads"],
        "exercise_tier": "pillar",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "goblet_squat",
        "name": "Goblet Squat",
        "instructions": "Hold a weight at your chest, squat down with control, then stand back up by driving through your feet.",
        "movement_type": "squat",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": ["glutes", "hamstrings", "core"],
        "equipment": ["dumbbell"],
        "tags": ["lower_body", "squat", "compound", "quads"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "bodyweight_squat",
        "name": "Bodyweight Squat",
        "instructions": "Squat down with control by bending hips and knees, then stand back up to full extension.",
        "movement_type": "squat",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": ["glutes", "hamstrings", "core"],
        "equipment": ["bodyweight"],
        "tags": ["lower_body", "squat", "bodyweight", "quads"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "split_squat",
        "name": "Split Squat",
        "instructions": "Stand in a split stance and lower your back knee toward the floor, then drive back up to standing.",
        "movement_type": "lunge",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": ["glutes", "hamstrings", "core"],
        "equipment": ["bodyweight"],
        "tags": ["lower_body", "lunge", "unilateral", "quads"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "bulgarian_split_squat",
        "name": "Bulgarian Split Squat",
        "instructions": "Place your rear foot on a bench and lower into a split squat, then drive back up to standing.",
        "movement_type": "lunge",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": ["glutes", "hamstrings", "core"],
        "equipment": ["bench", "bodyweight"],
        "tags": ["lower_body", "lunge", "unilateral", "quads"],
        "exercise_tier": "pillar",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "dumbbell_bulgarian_split_squat",
        "name": "Dumbbell Bulgarian Split Squat",
        "instructions": "Hold dumbbells and lower into a rear-foot-elevated split squat, then drive back up with control.",
        "movement_type": "lunge",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": ["glutes", "hamstrings", "core"],
        "equipment": ["bench", "dumbbell"],
        "tags": ["lower_body", "lunge", "unilateral", "quads"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "forward_lunge",
        "name": "Forward Lunge",
        "instructions": "Step forward into a lunge until both knees bend, then push back to the starting position.",
        "movement_type": "lunge",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": ["glutes", "hamstrings", "core"],
        "equipment": ["bodyweight"],
        "tags": ["lower_body", "lunge", "unilateral", "quads"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "walking_lunge",
        "name": "Walking Lunge",
        "instructions": "Take alternating lunge steps forward, lowering under control each rep and driving through the front foot.",
        "movement_type": "lunge",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": ["glutes", "hamstrings", "core"],
        "equipment": ["bodyweight"],
        "tags": ["lower_body", "lunge", "unilateral", "quads"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "reverse_lunge",
        "name": "Reverse Lunge",
        "instructions": "Step backward into a lunge and lower under control, then drive through the front foot to stand.",
        "movement_type": "lunge",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": ["glutes", "hamstrings", "core"],
        "equipment": ["bodyweight"],
        "tags": ["lower_body", "lunge", "unilateral", "quads"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "dumbbell_step_up",
        "name": "Dumbbell Step-Up",
        "instructions": "Hold dumbbells and step onto a bench, drive up to stand tall, then step down and repeat.",
        "movement_type": "step",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": ["glutes", "hamstrings", "calves", "core"],
        "equipment": ["bench", "dumbbell"],
        "tags": ["lower_body", "unilateral", "quads", "weighted"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "leg_press",
        "name": "Leg Press",
        "instructions": "Press the platform away by extending your knees, then lower it back down under control.",
        "movement_type": "press",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": ["glutes", "hamstrings"],
        "equipment": ["leg_press_machine"],
        "tags": ["lower_body", "machine", "compound", "quads"],
        "exercise_tier": "pillar",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "hack_squat",
        "name": "Hack Squat",
        "instructions": "Lower down on the hack squat machine, then drive up by extending your knees and hips.",
        "movement_type": "squat",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": ["glutes", "hamstrings"],
        "equipment": ["hack_squat_machine"],
        "tags": ["lower_body", "machine", "compound", "quads"],
        "exercise_tier": "pillar",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "smith_machine_squat",
        "name": "Smith Machine Squat",
        "instructions": "Squat down under the Smith bar with control, then stand back up to full extension.",
        "movement_type": "squat",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": ["glutes", "hamstrings", "core"],
        "equipment": ["smith_machine", "plates"],
        "tags": ["lower_body", "squat", "machine", "quads"],
        "exercise_tier": "pillar",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "smith_machine_front_squat",
        "name": "Smith Machine Front Squat",
        "instructions": "Squat down under the Smith bar with control, then stand back up to full extension.",
        "movement_type": "squat",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": ["glutes", "hamstrings", "core"],
        "equipment": ["smith_machine", "plates"],
        "tags": ["lower_body", "squat", "machine", "quads"],
        "exercise_tier": "pillar",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "leg_extension",
        "name": "Leg Extension",
        "instructions": "Extend your knees to lift the pad, then lower it back down slowly to the start position.",
        "movement_type": "extension",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": [],
        "equipment": ["leg_extension_machine"],
        "tags": ["lower_body", "isolation", "machine", "quads"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "sissy_squat",
        "name": "Sissy Squat",
        "instructions": "Lean back as knees travel forward to squat down, then contract quads to return to standing.",
        "movement_type": "squat",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": ["core"],
        "equipment": ["bodyweight"],
        "tags": ["lower_body", "squat", "isolation", "quads"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    },
    {
        "exercise_id": "jump_squat",
        "name": "Jump Squat",
        "instructions": "Squat down and jump explosively upward, then land softly and repeat.",
        "movement_type": "jump",
        "primary_muscle_group": "quads",
        "secondary_muscle_groups": ["glutes", "calves", "core"],
        "equipment": ["bodyweight"],
        "tags": ["lower_body", "plyometric", "power", "quads"],
        "exercise_tier": "accessory",
        "thumbnail_url": ""
    }
]
