"""
Workout Functionality Tests — Luke Miller
Covers kanban tasks for CS 462 testing plan.

Run: pytest test_workout_functionality.py -v
"""

import sys
import pytest

sys.path.insert(0, ".")

from backend.app.generator.generator import generate_workout, WorkoutGenerator
from backend.app.generator.workout import get_exercise_counts, DURATION_EXERCISE_COUNT
from backend.app.generator.exercise import GOAL_REP_RANGES
from backend.app.generator.programs import WorkoutType, get_program, get_next_workout_type


# ---------------------------------------------------------------------------
# Shared test fixtures
# ---------------------------------------------------------------------------

FAKE_USER_ID = "000000000000000000000001"

def _make_survey_data(**overrides) -> dict:
    """Build a test survey dict mirroring the real MongoDB schema."""
    base = {
        "user_id": FAKE_USER_ID,
        "name": "Test User",
        "experience_level": "intermediate",
        "goal": "build muscle",
        "workout_duration_minutes": 60,
        "include_cardio": True,
        "workout_days_per_week": 4,
        "program_id": 7,  # PPL
    }
    base.update(overrides)
    return base


# ===========================================================================
# 1. Survey answers generate the correct workout plan
# ===========================================================================

class TestSurveyGeneratesCorrectPlan:
    """Verify that different survey inputs map to the expected program/workout type."""

    def test_ppl_program_starts_with_push(self):
        result = generate_workout(
            FAKE_USER_ID,
            user_data=_make_survey_data(program_id=7),
            workout_count_override=0,
        )
        assert result["workout"]["workout_type"] == WorkoutType.PUSH.value

    def test_upper_lower_program_starts_with_upper(self):
        result = generate_workout(
            FAKE_USER_ID,
            user_data=_make_survey_data(program_id=5),
            workout_count_override=0,
        )
        assert result["workout"]["workout_type"] == WorkoutType.UPPER_BODY.value

    def test_goal_sets_correct_rep_range(self):
        result = generate_workout(
            FAKE_USER_ID,
            user_data=_make_survey_data(goal="build strength"),
            workout_count_override=0,
        )
        for ex in result["workout"]["exercises"]:
            # "build strength" → 4-6 rep range
            assert "4" in ex["reps"] or "5" in ex["reps"] or "6" in ex["reps"]

    def test_goal_sets_correct_set_count(self):
        result = generate_workout(
            FAKE_USER_ID,
            user_data=_make_survey_data(goal="build strength"),
            workout_count_override=0,
        )
        expected_sets = GOAL_REP_RANGES["build strength"]["sets"]
        for ex in result["workout"]["exercises"]:
            assert ex["sets"] == expected_sets


# ===========================================================================
# 2. Retaking survey updates user's active plan
# ===========================================================================

class TestRetakeSurveyUpdatesPlan:
    """Verify that generating with new survey data produces a different plan."""

    def test_changing_program_id_changes_workout_type(self):
        result_ppl = generate_workout(
            FAKE_USER_ID,
            user_data=_make_survey_data(program_id=7),
            workout_count_override=0,
        )
        result_ul = generate_workout(
            FAKE_USER_ID,
            user_data=_make_survey_data(program_id=5),
            workout_count_override=0,
        )
        assert result_ppl["workout"]["workout_type"] != result_ul["workout"]["workout_type"]

    def test_changing_goal_changes_sets(self):
        result_muscle = generate_workout(
            FAKE_USER_ID,
            user_data=_make_survey_data(goal="build muscle"),
            workout_count_override=0,
        )
        result_strength = generate_workout(
            FAKE_USER_ID,
            user_data=_make_survey_data(goal="build strength"),
            workout_count_override=0,
        )
        sets_muscle = result_muscle["workout"]["exercises"][0]["sets"]
        sets_strength = result_strength["workout"]["exercises"][0]["sets"]
        assert sets_muscle != sets_strength


# ===========================================================================
# 3. Generated workout contains expected exercise data
# ===========================================================================

class TestWorkoutExerciseData:
    """Every exercise must have name, sets, reps, instructions, and tier."""

    def test_exercises_have_required_fields(self):
        result = generate_workout(
            FAKE_USER_ID,
            user_data=_make_survey_data(),
            workout_count_override=0,
        )
        for ex in result["workout"]["exercises"]:
            assert ex["name"], "Exercise missing name"
            assert ex["sets"] > 0, "Exercise has 0 sets"
            assert ex["reps"], "Exercise missing reps"
            assert ex["exercise_tier"] in ("pillar", "accessory", "isolation"), \
                f"Unexpected tier: {ex['exercise_tier']}"

    def test_exercise_count_matches_duration(self):
        for duration in DURATION_EXERCISE_COUNT:
            result = generate_workout(
                FAKE_USER_ID,
                user_data=_make_survey_data(workout_duration_minutes=duration),
                workout_count_override=0,
            )
            counts = get_exercise_counts(duration)
            expected_total = counts["pillar"] + counts["accessory"] + counts["isolation"]
            actual = result["workout"]["exercise_count"]
            assert actual == expected_total, \
                f"Duration {duration}: expected {expected_total}, got {actual}"


# ===========================================================================
# 4. User can start and complete a workout
# ===========================================================================

class TestStartAndCompleteWorkout:
    """Workout generates successfully and produces a valid completable structure."""

    def test_generate_returns_success_structure(self):
        result = generate_workout(
            FAKE_USER_ID,
            user_data=_make_survey_data(),
            workout_count_override=0,
        )
        assert "workout" in result
        assert "program_day" in result
        assert "can_skip" in result
        assert result["program_day"] >= 1

    def test_workout_dict_has_all_fields(self):
        result = generate_workout(
            FAKE_USER_ID,
            user_data=_make_survey_data(),
            workout_count_override=0,
        )
        workout = result["workout"]
        assert workout["user_id"] == FAKE_USER_ID
        assert workout["workout_type"]
        assert workout["duration"] > 0
        assert workout["experience_level"]
        assert workout["goals"]
        assert isinstance(workout["exercises"], list)
        assert workout["exercise_count"] == len(workout["exercises"])

    def test_skip_preview_is_valid(self):
        result = generate_workout(
            FAKE_USER_ID,
            user_data=_make_survey_data(),
            workout_count_override=0,
        )
        valid_types = {wt.value for wt in WorkoutType}
        assert result["skip_preview"] in valid_types


# ===========================================================================
# 5. Completed workouts are saved to the database
#    (Unit-level: verify the payload shape matches what /workout/complete expects)
# ===========================================================================

class TestCompletedWorkoutPayload:
    """The generated workout dict matches the shape /workout/complete requires."""

    def test_payload_has_required_keys_for_completion(self):
        result = generate_workout(
            FAKE_USER_ID,
            user_data=_make_survey_data(),
            workout_count_override=0,
        )
        workout = result["workout"]
        # /workout/complete requires workout_type and duration
        assert "workout_type" in workout
        assert "duration" in workout
        assert isinstance(workout["exercises"], list)

    def test_exercises_have_ids_for_session_storage(self):
        result = generate_workout(
            FAKE_USER_ID,
            user_data=_make_survey_data(),
            workout_count_override=0,
        )
        for ex in result["workout"]["exercises"]:
            assert ex.get("exercise_id"), "Exercise missing exercise_id for DB storage"


# ===========================================================================
# 6. App handles missing or empty workout data gracefully
# ===========================================================================

class TestMissingDataHandling:
    """Generator raises or falls back cleanly when data is incomplete."""

    def test_missing_user_id_raises(self):
        gen = WorkoutGenerator("")
        with pytest.raises((ValueError, Exception)):
            gen.generate_workout()  # no user_data, no DB → should fail

    def test_none_duration_defaults(self):
        data = _make_survey_data()
        data["workout_duration_minutes"] = None
        # Should not crash — generator defaults None duration to 60
        result = generate_workout(FAKE_USER_ID, user_data=data, workout_count_override=0)
        assert result["workout"]["exercise_count"] > 0

    def test_unknown_goal_falls_back_to_general_fitness(self):
        result = generate_workout(
            FAKE_USER_ID,
            user_data=_make_survey_data(goal="something_invalid"),
            workout_count_override=0,
        )
        expected = GOAL_REP_RANGES["general fitness"]
        for ex in result["workout"]["exercises"]:
            assert ex["sets"] == expected["sets"]


# ===========================================================================
# 7. App does not show unsupported data (calories, steps, etc.)
# ===========================================================================

class TestNoUnsupportedData:
    """Generated workout dicts must not contain fields the app doesn't support."""

    UNSUPPORTED_FIELDS = {"calories_burned", "steps", "heart_rate", "distance", "pace"}

    def test_workout_dict_excludes_unsupported(self):
        result = generate_workout(
            FAKE_USER_ID,
            user_data=_make_survey_data(),
            workout_count_override=0,
        )
        workout = result["workout"]
        for field in self.UNSUPPORTED_FIELDS:
            assert field not in workout, f"Unsupported field '{field}' found in workout"

    def test_exercise_dicts_exclude_unsupported(self):
        result = generate_workout(
            FAKE_USER_ID,
            user_data=_make_survey_data(),
            workout_count_override=0,
        )
        for ex in result["workout"]["exercises"]:
            for field in self.UNSUPPORTED_FIELDS:
                assert field not in ex, f"Unsupported field '{field}' found in exercise"
