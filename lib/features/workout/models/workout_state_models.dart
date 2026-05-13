// lib/features/workout/models/workout_state_models.dart

enum WorkoutStatus { notStarted, inProgress, completed }

/// A single logged set for an exercise.
class LoggedSet {
  final int setNumber;
  double? weight;
  int? reps;
  bool isCompleted;

  LoggedSet({
    required this.setNumber,
    this.weight,
    this.reps,
    this.isCompleted = false,
  });

  LoggedSet copyWith({
    double? weight,
    int? reps,
    bool? isCompleted,
  }) {
    return LoggedSet(
      setNumber: setNumber,
      weight: weight ?? this.weight,
      reps: reps ?? this.reps,
      isCompleted: isCompleted ?? this.isCompleted,
    );
  }
}

/// Wraps the raw exercise data from the API with its logged set state.
class ExerciseState {
  /// The raw exercise map exactly as it comes from the API, e.g.:
  /// { "name": "Bench Press", "category": "chest", "sets": 3, "reps": "8-10", ... }
  final Map<String, dynamic> data;

  final List<LoggedSet> sets;

  ExerciseState({
    required this.data,
    required this.sets,
  });

  /// Build an ExerciseState from a raw exercise map.
  /// Reads the "sets" field to know how many LoggedSet entries to create.
  /// Adds recommended reps and weights based on previous performance 
  factory ExerciseState.fromMap(Map<String, dynamic> exerciseMap) {
    final setCount = (exerciseMap['sets'] as num?)?.toInt() ?? 3;

    // Pre-populate recommended weight and reps if available
    final recommendedWeight =
        (exerciseMap['recommended_weight'] as num?)?.toDouble();
    final repsValue = exerciseMap['reps']?.toString() ?? '';
    int? defaultReps;
    final parsed = int.tryParse(repsValue);
    if (parsed != null) {
      defaultReps = parsed;
    } else if (repsValue.contains('-')) {
      // Range like "8-12" — use the lower bound as the starting point
      defaultReps = int.tryParse(repsValue.split('-').first.trim());
    }

    return ExerciseState(
      data: exerciseMap,
      sets: List.generate(
        setCount,
        (i) => LoggedSet(
          setNumber: i + 1,
          weight: recommendedWeight,
          reps: defaultReps,
        ),
      ),
    );
  }

  String get name => data['name']?.toString() ?? 'Unknown';
  String get category => data['category']?.toString() ?? '';

  /// True when every set has been marked complete.
  bool get isFullyLogged => sets.isNotEmpty && sets.every((s) => s.isCompleted);

  ExerciseState copyWithUpdatedSet(int setIndex, LoggedSet updatedSet) {
    final newSets = List<LoggedSet>.from(sets);
    newSets[setIndex] = updatedSet;
    return ExerciseState(data: data, sets: newSets);
  }
}

/// The full in-flight workout, combining API metadata with live UI state.
class ActiveWorkout {
  /// The raw top-level workout map: workout_type, duration, etc.
  final Map<String, dynamic> workoutMeta;

  final List<ExerciseState> exercises;

  WorkoutStatus status;

  /// Which exercise page the user is currently on (0-indexed).
  int currentExerciseIndex;

  /// program_day value returned by the API — needed for skip calls.
  final int programDay;

  /// Whether the backend says this workout can be skipped.
  final bool canSkip;

  ActiveWorkout({
    required this.workoutMeta,
    required this.exercises,
    this.status = WorkoutStatus.notStarted,
    this.currentExerciseIndex = 0,
    required this.programDay,
    this.canSkip = true,
  });

  /// Parse the dict returned by the /generate or /skip API endpoint:
  /// {
  ///   "workout": { "workout_type": ..., "exercises": [...], ... },
  ///   "program_day": 3,
  ///   "can_skip": true,
  ///   "skip_preview": "upper"
  /// }
  factory ActiveWorkout.fromApiResponse(Map<String, dynamic> response) {
    final workoutMap = (response['workout'] as Map?)?.cast<String, dynamic>() ?? {};
    final rawExercises = workoutMap['exercises'] as List<dynamic>? ?? [];

    return ActiveWorkout(
      workoutMeta: workoutMap,
      exercises: rawExercises
          .map((e) => ExerciseState.fromMap((e as Map).cast<String, dynamic>()))
          .toList(),
      programDay: (response['program_day'] as num?)?.toInt() ?? 1,
      canSkip: response['can_skip'] as bool? ?? true,
    );
  }

  int get totalExercises => exercises.length;

  bool get isCompleted => status == WorkoutStatus.completed;

  /// How many exercises have all sets logged.
  int get completedExerciseCount =>
      exercises.where((e) => e.isFullyLogged).length;
}