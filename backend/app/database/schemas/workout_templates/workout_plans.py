# backend/app/database/schemas/workout_templates/workout_plans.py

"""
Module for managing workout templates.
"""

# Workout templates
WORKOUTS_TEMPLATES = [
    {
        "workout_plan_id": "2day_upper_lower",
        "name": "2-Day Program (Upper/Lower)",
        "days_per_week": 2,
        "version": 1,
        "schedule": [
            {"day": 1, "focus": "Upper Body"},
            {"day": 2, "focus": "Lower Body"}
        ],
        "description": "Ideal for busy schedules. Emphasizes compound lifts and overall balance."
    },
    {
        "workout_plan_id": "2day_full_body_cardio",
        "name": "2-Day Program (Full Body/Cardio)",
        "days_per_week": 2,
        "version": 1,
        "schedule": [
            {"day": 1, "focus": "Full Body"},
            {"day": 2, "focus": "Cardio"}
        ],
        "description": "Ideal for busy schedules. Emphasizes Full Body workouts and cardio."
    },
    {
        "workout_plan_id": "3day_push_pull_legs",
        "name": "3-Day Program (Push, Pull, Legs)",
        "days_per_week": 3,
        "version": 1,
        "schedule": [
            {"day": 1, "focus": "Push"},
            {"day": 2, "focus": "Pull"},
            {"day": 3, "focus": "Legs"}
        ],
        "description": "Ideal for busy schedules. Emphasizes compound lifts."
    },
    {
        "workout_plan_id": "3day_upper_cardio_lower",
        "name": "3-Day Program (Upper/Cardio/Lower)",
        "days_per_week": 3,
        "version": 1,
        "schedule": [
            {"day": 1, "focus": "Upper Body"},
            {"day": 2, "focus": "Cardio"},
            {"day": 3, "focus": "Lower Body"}
        ],
        "description": "Combines resistance training with cardio to support endurance and fat loss."
    },
    {
        "workout_plan_id": "4day_upper_lower_split",
        "name": "4-Day Program (Upper/Lower Split)",
        "days_per_week": 4,
        "version": 1,
        "schedule": [
            {"day": 1, "focus": "Upper Body"},
            {"day": 2, "focus": "Lower Body"},
            {"day": 3, "focus": "Upper Body"},
            {"day": 4, "focus": "Lower Body"}
        ],
        "description": "Traditional Upper/Lower strength split to maximize recovery and progressive overload."
    },
    {
        "workout_plan_id": "4day_push_pull_legs_cardio_alt",
        "name": "4-Day Program (Push, Pull, Legs, Cardio)",
        "days_per_week": 4,
        "version": 2,
        "schedule": [
            {"day": 1, "focus": "Push"},
            {"day": 2, "focus": "Pull"},
            {"day": 3, "focus": "Legs"},
            {"day": 4, "focus": "Cardio"}
        ],
        "description": "Combines Full Body strength and conditioning for balanced endurance and toning."
    },
    {
        "workout_plan_id": "5day_push_pull_legs",
        "name": "5-Day Program (Push/Pull/Legs/Upper/Lower)",
        "days_per_week": 5,
        "version": 1,
        "schedule": [
            {"day": 1, "focus": "Push"},
            {"day": 2, "focus": "Pull"},
            {"day": 3, "focus": "Legs"},
            {"day": 4, "focus": "Upper Body"},
            {"day": 5, "focus": "Lower Body"}
        ],
        "description": "Five-day split designed for intermediate lifters focused on strength and muscle balance."
    },
    {
        "workout_plan_id": "5day_upper_lower_cardio",
        "name": "5-Day Program (Upper/Lower/Cardio Hybrid)",
        "days_per_week": 5,
        "version": 2,
        "schedule": [
            {"day": 1, "focus": "Upper Body"},
            {"day": 2, "focus": "Lower Body"},
            {"day": 3, "focus": "Cardio"},
            {"day": 4, "focus": "Upper Body"},
            {"day": 5, "focus": "Lower Body"}
        ],
        "description": "Mixes resistance and cardio for overall fitness, ideal for weight loss phases."
    },
    {
        "workout_plan_id": "6day_push_pull_legs_cardio_upper_lower",
        "name": "6-Day Program (Push/Pull/Legs/Cardio/Upper/Lower)",
        "days_per_week": 6,
        "version": 1,
        "schedule": [
            {"day": 1, "focus": "Push"},
            {"day": 2, "focus": "Pull"},
            {"day": 3, "focus": "Legs"},
            {"day": 4, "focus": "Cardio"},
            {"day": 5, "focus": "Upper Body"},
            {"day": 6, "focus": "Lower Body"}
        ],
        "description": "Advanced 6-day routine combining strength, hypertrophy, and conditioning."
    },
    {
        "workout_plan_id": "6day_push_pull_legs",
        "name": "6-Day Program (Push/Pull/Legs)",
        "days_per_week": 6,
        "version": 1,
        "schedule": [
            {"day": 1, "focus": "Push"},
            {"day": 2, "focus": "Pull"},
            {"day": 3, "focus": "Legs"},
            {"day": 4, "focus": "Push"},
            {"day": 5, "focus": "Pull"},
            {"day": 6, "focus": "Legs"}
        ],
        "description": "Advanced 6-day routine combining strength and hypertrophy."
    }
]
