// lib/features/shared/services/workout_provider.dart

import 'package:flutter/foundation.dart';
import 'package:personal_trainer_app/features/workout/models/workout_state_models.dart';

class WorkoutProvider extends ChangeNotifier {
  ActiveWorkout? _activeWorkout;

  // ─── Read-only access ────────────────────────────────────────────────────────

  ActiveWorkout? get activeWorkout => _activeWorkout;

  bool get hasWorkout => _activeWorkout != null;

  WorkoutStatus get status =>
      _activeWorkout?.status ?? WorkoutStatus.notStarted;

  List<ExerciseState> get exercises => _activeWorkout?.exercises ?? [];

  int get currentExerciseIndex => _activeWorkout?.currentExerciseIndex ?? 0;

  /// Kept for backwards compatibility with existing WorkoutPage calls
  /// that read `workoutProvider.currentWorkout`.
  /// Remove once WorkoutPage is fully migrated to use [activeWorkout].
  Map<String, dynamic>? get currentWorkout {
    if (_activeWorkout == null) return null;
    return {
      'workout': _activeWorkout!.workoutMeta,
      'program_day': _activeWorkout!.programDay,
      'can_skip': _activeWorkout!.canSkip,
    };
  }

  // ─── Workout lifecycle ───────────────────────────────────────────────────────

  /// Call this when the API returns a new workout (generate or skip).
  /// Parses the raw response and resets all state.
  void setWorkout(Map<String, dynamic> apiResponse) {
    _activeWorkout = ActiveWorkout.fromApiResponse(apiResponse);
    notifyListeners();
  }

  void clearWorkout() {
    _activeWorkout = null;
    notifyListeners();
  }

  /// Transitions status from [notStarted] → [inProgress] and resets page index.
  void startWorkout() {
    if (_activeWorkout == null) return;
    _activeWorkout!.status = WorkoutStatus.inProgress;
    _activeWorkout!.currentExerciseIndex = 0;
    notifyListeners();
  }

  /// Transitions status to [completed].
  void finishWorkout() {
    if (_activeWorkout == null) return;
    _activeWorkout!.status = WorkoutStatus.completed;
    notifyListeners();
  }

  // ─── Navigation state ────────────────────────────────────────────────────────

  /// Persist which exercise page the user is on so navigating away and back
  /// resumes at the same position.
  void setCurrentExercise(int index) {
    if (_activeWorkout == null) return;
    if (index < 0 || index >= _activeWorkout!.totalExercises) return;
    _activeWorkout!.currentExerciseIndex = index;
    notifyListeners();
  }

  // ─── Set logging ─────────────────────────────────────────────────────────────

  /// Update weight and/or reps for a specific set.
  void updateSet(
    int exerciseIndex,
    int setIndex, {
    double? weight,
    int? reps,
  }) {
    if (_activeWorkout == null) return;
    final exercises = _activeWorkout!.exercises;
    if (exerciseIndex < 0 || exerciseIndex >= exercises.length) return;

    final exercise = exercises[exerciseIndex];
    if (setIndex < 0 || setIndex >= exercise.sets.length) return;

    final updatedSet = exercise.sets[setIndex].copyWith(
      weight: weight,
      reps: reps,
    );
    exercises[exerciseIndex] =
        exercise.copyWithUpdatedSet(setIndex, updatedSet);
    notifyListeners();
  }

  /// Append a new set to the exercise, copying the last set's weight/reps.
  void addSet(int exerciseIndex) {
    if (_activeWorkout == null) return;
    final exercises = _activeWorkout!.exercises;
    if (exerciseIndex < 0 || exerciseIndex >= exercises.length) return;
    final exercise = exercises[exerciseIndex];
    final last = exercise.sets.isNotEmpty ? exercise.sets.last : null;
    final newSets = List<LoggedSet>.from(exercise.sets)
      ..add(LoggedSet(
        setNumber: exercise.sets.length + 1,
        weight: last?.weight,
        reps: last?.reps,
      ));
    exercises[exerciseIndex] = ExerciseState(data: exercise.data, sets: newSets);
    notifyListeners();
  }

  /// Remove the set at [setIndex]. No-op if only one set remains.
  void removeSet(int exerciseIndex, int setIndex) {
    if (_activeWorkout == null) return;
    final exercises = _activeWorkout!.exercises;
    if (exerciseIndex < 0 || exerciseIndex >= exercises.length) return;
    final exercise = exercises[exerciseIndex];
    if (exercise.sets.length <= 1) return;
    if (setIndex < 0 || setIndex >= exercise.sets.length) return;
    final newSets = List<LoggedSet>.from(exercise.sets)..removeAt(setIndex);
    final renumbered = newSets.asMap().entries.map((e) => LoggedSet(
      setNumber: e.key + 1,
      weight: e.value.weight,
      reps: e.value.reps,
      isCompleted: e.value.isCompleted,
    )).toList();
    exercises[exerciseIndex] = ExerciseState(data: exercise.data, sets: renumbered);
    notifyListeners();
  }

  /// Toggle a set's completed checkmark.
  void toggleSetComplete(int exerciseIndex, int setIndex) {
    if (_activeWorkout == null) return;
    final exercises = _activeWorkout!.exercises;
    if (exerciseIndex < 0 || exerciseIndex >= exercises.length) return;

    final exercise = exercises[exerciseIndex];
    if (setIndex < 0 || setIndex >= exercise.sets.length) return;

    final current = exercise.sets[setIndex];
    final updatedSet = current.copyWith(isCompleted: !current.isCompleted);
    exercises[exerciseIndex] =
        exercise.copyWithUpdatedSet(setIndex, updatedSet);
    notifyListeners();
  }

  // ─── Exercise list mutations (stubs for overview screen) ─────────────────────

  /// Add a new exercise to the end of the list.
  /// [exerciseMap] should be in the same shape as API exercise objects.
  void addExercise(Map<String, dynamic> exerciseMap) {
    if (_activeWorkout == null) return;
    _activeWorkout!.exercises.add(ExerciseState.fromMap(exerciseMap));
    notifyListeners();
  }

  /// Replace the exercise at [index] with a new one, preserving list position.
  void replaceExercise(int index, Map<String, dynamic> exerciseMap) {
    if (_activeWorkout == null) return;
    if (index < 0 || index >= _activeWorkout!.exercises.length) return;
    _activeWorkout!.exercises[index] = ExerciseState.fromMap(exerciseMap);
    notifyListeners();
  }

  /// Remove the exercise at [index].
  void removeExercise(int index) {
    if (_activeWorkout == null) return;
    if (index < 0 || index >= _activeWorkout!.exercises.length) return;
    _activeWorkout!.exercises.removeAt(index);
    // Keep currentExerciseIndex in bounds after removal.
    if (_activeWorkout!.currentExerciseIndex >=
        _activeWorkout!.exercises.length) {
      _activeWorkout!.currentExerciseIndex =
          (_activeWorkout!.exercises.length - 1).clamp(0, double.maxFinite.toInt());
    }
    notifyListeners();
  }
}