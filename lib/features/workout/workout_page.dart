// lib/features/workout/workout_page.dart
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:personal_trainer_app/features/workout/services/workout_api.dart';
import 'package:personal_trainer_app/features/workout/services/workout_provider.dart';
import 'package:personal_trainer_app/features/workout/models/workout_state_models.dart';
import 'package:personal_trainer_app/features/shared/widgets/exercise_card.dart';
import 'package:personal_trainer_app/features/shared/services/current_user_provider.dart';
import 'package:personal_trainer_app/features/workout/exercise_detail_screen.dart';
import 'package:personal_trainer_app/features/workout/workout_complete_screen.dart';

class WorkoutPage extends StatefulWidget {
  const WorkoutPage({super.key});

  @override
  State<WorkoutPage> createState() => _WorkoutPageState();
}

class _WorkoutPageState extends State<WorkoutPage> {
  bool _isLoading = false;
  late final PageController _pageController;

  // Keyed by (exerciseIndex, setIndex) → controller for weight / reps.
  // Built once when the workout starts and disposed with the widget.
  final Map<(int, int), TextEditingController> _weightControllers = {};
  final Map<(int, int), TextEditingController> _repsControllers = {};

  @override
  void initState() {
    super.initState();
    final provider = context.read<WorkoutProvider>();
    final savedIndex = provider.currentExerciseIndex;
    _pageController = PageController(initialPage: savedIndex);
    _buildControllers(provider.exercises);
  }

  /// Creates TextEditingControllers for every (exercise, set) pair,
  /// pre-populated from any already-logged values in state.
  void _buildControllers(List<ExerciseState> exercises) {
    _disposeControllers();
    for (var ei = 0; ei < exercises.length; ei++) {
      final sets = exercises[ei].sets;
      for (var si = 0; si < sets.length; si++) {
        final s = sets[si];
        _weightControllers[(ei, si)] = TextEditingController(
          text: s.weight != null ? s.weight.toString() : '',
        );
        _repsControllers[(ei, si)] = TextEditingController(
          text: s.reps != null ? s.reps.toString() : '',
        );
      }
    }
  }

  void _disposeControllers() {
    for (final c in _weightControllers.values) c.dispose();
    for (final c in _repsControllers.values) c.dispose();
    _weightControllers.clear();
    _repsControllers.clear();
  }

  @override
  void dispose() {
    _pageController.dispose();
    _disposeControllers();
    super.dispose();
  }

  Map<String, dynamic> _buildUserData() {
    final mongoUserId = context.read<CurrentUserProvider>().mongoUserId;
    return {'user_id': mongoUserId};
  }

  Future<void> _generateWorkout() async {
    setState(() => _isLoading = true);
    final result = await WorkoutApiService.generateWorkout(_buildUserData());
    if (!mounted) return;
    if (result != null && result['status'] == 'success') {
      context.read<WorkoutProvider>().setWorkout(result['workout']);
      _buildControllers(context.read<WorkoutProvider>().exercises);
    }
    setState(() => _isLoading = false);
  }

  /// Regenerates the current workout type by passing the current program day
  /// back as an override — push stays push, pull stays pull, etc.
  Future<void> _regenerateWorkout() async {
    setState(() => _isLoading = true);
    final provider = context.read<WorkoutProvider>();
    // programDay is 1-indexed; subtract 1 to land on the same program position.
    final currentDay = (provider.activeWorkout?.programDay ?? 1) - 1;
    final result = await WorkoutApiService.generateWorkout(
      _buildUserData(),
      workoutCountOverride: currentDay,
    );
    if (!mounted) return;
    if (result != null && result['status'] == 'success') {
      provider.setWorkout(result['workout']);
      _buildControllers(provider.exercises);
    }
    setState(() => _isLoading = false);
  }

  Future<void> _skipWorkout() async {
    setState(() => _isLoading = true);
    final provider = context.read<WorkoutProvider>();
    final currentDay = provider.activeWorkout?.programDay ?? 1;
    final result = await WorkoutApiService.skipWorkout(
      _buildUserData(),
      currentDay,
    );
    if (!mounted) return;
    if (result != null && result['status'] == 'success') {
      provider.setWorkout(result['workout']);
      _buildControllers(provider.exercises);
    }
    setState(() => _isLoading = false);
  }

  void _startWorkout() {
    final provider = context.read<WorkoutProvider>();
    provider.startWorkout();
    _buildControllers(provider.exercises);
    if (_pageController.hasClients) {
      _pageController.jumpToPage(0);
    }
  }

  // ─── Exercise picker ──────────────────────────────────────────────────────

  /// Opens the exercise picker bottom sheet.
  /// If [swapIndex] is non-null, the chosen exercise replaces that slot.
  /// If null, the chosen exercise is appended to the list.
  Future<void> _openExercisePicker({int? swapIndex}) async {
    // Fetch exercise list from the backend.
    final exercises = await WorkoutApiService.getExercises();

    if (!mounted) return;

    if (exercises == null || exercises.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Could not load exercises. Try again.')),
      );
      return;
    }

    await showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(16)),
      ),
      builder: (_) => _ExercisePickerSheet(
        exercises: exercises,
        onPicked: (exerciseMap) {
          final provider = context.read<WorkoutProvider>();
          if (swapIndex != null) {
            provider.replaceExercise(swapIndex, exerciseMap);
          } else {
            provider.addExercise(exerciseMap);
          }
        },
      ),
    );
  }

  // ─── Delete with undo snackbar ────────────────────────────────────────────

  void _deleteExercise(int index, String name) {
    final provider = context.read<WorkoutProvider>();

    // Capture a copy of the exercise before removing it so we can undo.
    final removedData = Map<String, dynamic>.from(
      provider.exercises[index].data,
    );

    provider.removeExercise(index);

    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(
        SnackBar(
          content: Text('Removed "$name"'),
          action: SnackBarAction(
            label: 'Undo',
            onPressed: () {
              // Re-insert at the same position.
              final p = context.read<WorkoutProvider>();
              p.addExercise(removedData);
              // addExercise always appends; if order matters we'd need
              // an insertExercise(index, map) — add that to WorkoutProvider
              // if position preservation becomes a requirement.
            },
          ),
        ),
      );
  }

  // ─── Completion payload ───────────────────────────────────────────────────

  Map<String, dynamic>? _buildCompletionPayload() {
    final provider = context.read<WorkoutProvider>();
    final active = provider.activeWorkout;
    if (active == null) return null;

    // Build "logged_exercises" from your UI state model (even if weight/reps are null today).
    final loggedExercises = active.exercises.map((ex) {
      final exId = (ex.data['exercise_id'] ?? ex.data['id'])?.toString();
      return {
        'exercise_id': exId,
        'name': ex.name,
        'sets': ex.sets.map((s) {
          return {
            'set_number': s.setNumber,
            'weight': s.weight,
            'reps': s.reps,
            'is_completed': s.isCompleted,
          };
        }).toList(),
      };
    }).toList();

    return {
      'workout': {
        ...active.workoutMeta,
        'logged_exercises': loggedExercises, // <-- what backend prefers
      },
      'program_day': active.programDay,
      'can_skip': active.canSkip,
    };
  }

  Future<void> _completeAndFinishWorkout() async {
    setState(() => _isLoading = true);
    try {
      final mongoUserId = context.read<CurrentUserProvider>().mongoUserId;
      final payload = _buildCompletionPayload();

      await WorkoutApiService.completeWorkout(
        userId: mongoUserId!.trim(),
        workoutPayload: payload!,
      );

      final next = await WorkoutApiService.generateWorkout(
        {'user_id': mongoUserId.trim()},
      );

      if (!mounted) return;

      if (next != null && next['status'] == 'success') {
        context.read<WorkoutProvider>().setWorkout(next['workout']);
      } else {
        context.read<WorkoutProvider>().clearWorkout();
      }

      Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => const WorkoutCompleteScreen()),
      );
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  // void _finishWorkout() {
  //   context.read<WorkoutProvider>().finishWorkout();
  // }

  // ─── Build ────────────────────────────────────────────────────────────────

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<WorkoutProvider>();
    final active = provider.activeWorkout;

    if (active == null) {
      return Scaffold(
        appBar: AppBar(title: const Text("Workout Starter")),
        body: Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(Icons.fitness_center, size: 64, color: Colors.grey),
              const SizedBox(height: 16),
              const Text('No workout generated yet',
                  style: TextStyle(fontSize: 18)),
              const SizedBox(height: 16),
              ElevatedButton(
                onPressed: _isLoading ? null : _generateWorkout,
                child: _isLoading
                    ? const SizedBox(
                        width: 20,
                        height: 20,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Text('Generate Workout'),
              ),
            ],
          ),
        ),
      );
    }

    final isWorkoutActive = active.status == WorkoutStatus.inProgress;
    final exercises = active.exercises;
    final currentIndex = active.currentExerciseIndex;

    return Scaffold(
      appBar: AppBar(
        title: Text(
          isWorkoutActive
              ? "Exercise ${currentIndex + 1} of ${exercises.length}"
              : "Workout Ready",
        ),
        backgroundColor: const Color.fromARGB(255, 52, 151, 61),
        foregroundColor: Colors.white,
      ),
      body: isWorkoutActive
          ? _buildPagedTrackingView(exercises, currentIndex)
          : _buildStartView(active),
    );
  }

  // ─── Overview / start view ────────────────────────────────────────────────

  Widget _buildStartView(ActiveWorkout active) {
    final exercises = active.exercises;
    final meta = active.workoutMeta;

    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          const Icon(Icons.fitness_center, size: 100, color: Colors.blueAccent),
          const SizedBox(height: 20),
          Text(
            meta['workout_type']?.toString().toUpperCase() ?? "WORKOUT",
            style: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
          ),
          Text(
            "${meta['duration']} min | ${exercises.length} Exercises",
            style: const TextStyle(color: Colors.grey),
          ),
          const SizedBox(height: 16),
          SizedBox(
            width: 420,
            child: Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // ── Header row ──────────────────────────────────────────
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          'Exercises (${exercises.length})',
                          style: const TextStyle(fontWeight: FontWeight.bold),
                        ),
                        // Add exercise button
                        TextButton.icon(
                          onPressed: () => _openExercisePicker(),
                          icon: const Icon(Icons.add, size: 18),
                          label: const Text('Add'),
                          style: TextButton.styleFrom(
                            foregroundColor: Colors.blueAccent,
                            padding: const EdgeInsets.symmetric(
                                horizontal: 8, vertical: 4),
                          ),
                        ),
                      ],
                    ),
                    const Divider(),

                    // ── Exercise list ────────────────────────────────────────
                    SizedBox(
                      height: 240,
                      child: exercises.isEmpty
                          ? const Center(
                              child: Text(
                                'No exercises — tap Add to get started.',
                                style: TextStyle(color: Colors.grey),
                              ),
                            )
                          : ListView.builder(
                              itemCount: exercises.length,
                              itemBuilder: (context, index) {
                                final exercise = exercises[index];
                                final thumb = (exercise.data['thumbnail_url'] ??
                                        exercise.data['thumbnailUrl'] ??
                                        exercise.data['thumbnail'] ??
                                        '')
                                    .toString()
                                    .trim();

                                return _EditableExerciseRow(
                                  index: index,
                                  exercise: exercise,
                                  thumbnailUrl: thumb.isEmpty ? null : thumb,
                                  onSwap: () =>
                                      _openExercisePicker(swapIndex: index),
                                  onDelete: () =>
                                      _deleteExercise(index, exercise.name),
                                  onTap: () => Navigator.push(
                                    context,
                                    MaterialPageRoute(
                                      builder: (_) => ExerciseDetailScreen(
                                        exerciseIndex: index,
                                        onFinish: _completeAndFinishWorkout,
                                      ),
                                    ),
                                  ),
                                );
                              },
                            ),
                    ),
                  ],
                ),
              ),
            ),
          ),
          const SizedBox(height: 24),
          ElevatedButton(
            onPressed: exercises.isEmpty ? null : _startWorkout,
            style: ElevatedButton.styleFrom(
              padding:
                  const EdgeInsets.symmetric(horizontal: 50, vertical: 15),
            ),
            child: const Text("START WORKOUT"),
          ),
          const SizedBox(height: 12),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              OutlinedButton(
                onPressed: _isLoading ? null : _skipWorkout,
                child: _isLoading
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Text("Skip Workout"),
              ),
              const SizedBox(width: 12),
              TextButton(
                onPressed: _isLoading ? null : _regenerateWorkout,
                child: const Text("Regenerate"),
              ),
            ],
          ),
        ],
      ),
    );
  }

  // ─── Active tracking view (unchanged) ────────────────────────────────────

  Widget _buildPagedTrackingView(
      List<ExerciseState> exercises, int currentIndex) {
    return Column(
      children: [
        LinearProgressIndicator(
          value: exercises.isEmpty ? 0 : (currentIndex + 1) / exercises.length,
          backgroundColor: Colors.grey[300],
          color: Colors.blueAccent,
          minHeight: 8,
        ),
        Expanded(
          child: PageView.builder(
            controller: _pageController,
            physics: const NeverScrollableScrollPhysics(),
            onPageChanged: (index) =>
                context.read<WorkoutProvider>().setCurrentExercise(index),
            itemCount: exercises.length,
            itemBuilder: (context, index) =>
                _buildExercisePage(exercises[index], index),
          ),
        ),
        _buildNavigationButtons(exercises, currentIndex),
      ],
    );
  }

  Widget _buildExercisePage(ExerciseState exercise, int exerciseIndex) {
    // Watch the provider so set-completion changes (checkbox) trigger a rebuild.
    context.watch<WorkoutProvider>();
    return Padding(
      padding: const EdgeInsets.all(24.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            exercise.category.toUpperCase(),
            style: const TextStyle(
              color: Colors.blueAccent,
              fontWeight: FontWeight.bold,
              letterSpacing: 1.5,
            ),
          ),
          Text(
            exercise.name,
            style: const TextStyle(fontSize: 32, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 30),
          _buildSetHeader(),
          Expanded(
            child: ListView(
              children: List.generate(
                exercise.sets.length,
                (setIndex) => _buildSetRow(exerciseIndex, setIndex),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildNavigationButtons(
      List<ExerciseState> exercises, int currentIndex) {
    final bool isLastPage = currentIndex == exercises.length - 1;
    return Container(
      padding: const EdgeInsets.all(20),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(
            children: [
              if (currentIndex > 0)
                Expanded(
                  child: OutlinedButton(
                    onPressed: () => _pageController.previousPage(
                      duration: const Duration(milliseconds: 300),
                      curve: Curves.easeInOut,
                    ),
                    child: const Text("BACK"),
                  ),
                )
              else
                const Spacer(),
              const SizedBox(width: 20),
              Expanded(
                flex: 2,
                child: ElevatedButton(
                  style: ElevatedButton.styleFrom(
                    backgroundColor:
                        isLastPage ? Colors.green : Colors.blueAccent,
                    foregroundColor: Colors.white,
                  ),
                  onPressed: () {
                    if (isLastPage) {
                      // _finishWorkout();
                      _completeAndFinishWorkout();
                    } else {
                      _pageController.nextPage(
                        duration: const Duration(milliseconds: 300),
                        curve: Curves.easeInOut,
                      );
                    }
                  },
                  child: Text(isLastPage ? "FINISH WORKOUT" : "NEXT EXERCISE"),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
        ],
      ),
    );
  }

  /// Marks a set complete when both weight and reps are filled in,
  /// and incomplete when either is cleared.
  void _syncSetCompletion(
      WorkoutProvider provider, int exerciseIndex, int setIndex) {
    final key = (exerciseIndex, setIndex);
    final hasWeight =
        (_weightControllers[key]?.text ?? '').trim().isNotEmpty;
    final hasReps = (_repsControllers[key]?.text ?? '').trim().isNotEmpty;
    final shouldBeComplete = hasWeight && hasReps;
    final isComplete =
        provider.exercises[exerciseIndex].sets[setIndex].isCompleted;
    if (shouldBeComplete != isComplete) {
      provider.toggleSetComplete(exerciseIndex, setIndex);
    }
  }

  Widget _buildSetHeader() {
    return const Padding(
      padding: EdgeInsets.only(bottom: 10),
      child: Row(
        children: [
          Expanded(
              flex: 1,
              child: Text("SET",
                  style: TextStyle(
                      fontWeight: FontWeight.bold, color: Colors.grey))),
          Expanded(
              flex: 2,
              child: Text("WEIGHT",
                  textAlign: TextAlign.center,
                  style: TextStyle(
                      fontWeight: FontWeight.bold, color: Colors.grey))),
          Expanded(
              flex: 2,
              child: Text("REPS",
                  textAlign: TextAlign.center,
                  style: TextStyle(
                      fontWeight: FontWeight.bold, color: Colors.grey))),

        ],
      ),
    );
  }

  Widget _buildSetRow(int exerciseIndex, int setIndex) {
    final provider = context.read<WorkoutProvider>();
    final setNum = setIndex + 1;
    final key = (exerciseIndex, setIndex);
    final weightCtrl = _weightControllers[key];
    final repsCtrl = _repsControllers[key];

    // Guard: controllers missing means the workout was just loaded without
    // _buildControllers being called yet (e.g. app resumed). Build them now.
    if (weightCtrl == null || repsCtrl == null) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) setState(() => _buildControllers(provider.exercises));
      });
      return const SizedBox.shrink();
    }

    final isCompleted =
        provider.exercises[exerciseIndex].sets[setIndex].isCompleted;

    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8.0),
      child: Row(
        children: [
          // ── Set number ──────────────────────────────────────────────────────
          Expanded(
            flex: 1,
            child: CircleAvatar(
              radius: 15,
              backgroundColor: isCompleted
                  ? Colors.green.withOpacity(0.2)
                  : Colors.blueAccent.withOpacity(0.1),
              child: Text("$setNum", style: const TextStyle(fontSize: 12)),
            ),
          ),
          const SizedBox(width: 10),

          // ── Weight ──────────────────────────────────────────────────────────
          Expanded(
            flex: 2,
            child: TextField(
              controller: weightCtrl,
              keyboardType:
                  const TextInputType.numberWithOptions(decimal: true),
              textAlign: TextAlign.center,
              decoration: InputDecoration(
                hintText: "0",
                contentPadding: const EdgeInsets.symmetric(vertical: 10),
                border:
                    OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
              ),
              onChanged: (val) {
                final parsed = double.tryParse(val);
                provider.updateSet(exerciseIndex, setIndex, weight: parsed);
                _syncSetCompletion(provider, exerciseIndex, setIndex);
              },
            ),
          ),
          const SizedBox(width: 10),

          // ── Reps ────────────────────────────────────────────────────────────
          Expanded(
            flex: 2,
            child: TextField(
              controller: repsCtrl,
              keyboardType: TextInputType.number,
              textAlign: TextAlign.center,
              decoration: InputDecoration(
                hintText: "0",
                contentPadding: const EdgeInsets.symmetric(vertical: 10),
                border:
                    OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
              ),
              onChanged: (val) {
                final parsed = int.tryParse(val);
                provider.updateSet(exerciseIndex, setIndex, reps: parsed);
                _syncSetCompletion(provider, exerciseIndex, setIndex);
              },
            ),
          ),
        ],
      ),
    );
  }
}

// =============================================================================
// _EditableExerciseRow
// A single exercise row in the overview list with swap + delete actions.
// =============================================================================
class _EditableExerciseRow extends StatelessWidget {
  const _EditableExerciseRow({
    required this.index,
    required this.exercise,
    required this.thumbnailUrl,
    required this.onSwap,
    required this.onDelete,
    required this.onTap,
  });

  final int index;
  final ExerciseState exercise;
  final String? thumbnailUrl;
  final VoidCallback onSwap;
  final VoidCallback onDelete;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 2),
      child: Row(
        children: [
          // Existing ExerciseCard takes up the bulk of the row.
          Expanded(
            child: ExerciseCard(
              title: "${index + 1}. ${exercise.name}",
              thumbnailUrl: thumbnailUrl,
              onTap: onTap,
            ),
          ),
          // Swap button
          IconButton(
            tooltip: 'Swap exercise',
            icon: const Icon(Icons.swap_horiz, color: Colors.blueAccent),
            onPressed: onSwap,
            visualDensity: VisualDensity.compact,
          ),
          // Delete button
          IconButton(
            tooltip: 'Remove exercise',
            icon: const Icon(Icons.delete_outline, color: Colors.redAccent),
            onPressed: onDelete,
            visualDensity: VisualDensity.compact,
          ),
        ],
      ),
    );
  }
}

// =============================================================================
// _ExercisePickerSheet
// Bottom sheet that lists all available exercises with a search filter.
// Calls [onPicked] with the selected exercise map and dismisses itself.
// =============================================================================
class _ExercisePickerSheet extends StatefulWidget {
  const _ExercisePickerSheet({
    required this.exercises,
    required this.onPicked,
  });

  final List<Map<String, dynamic>> exercises;
  final void Function(Map<String, dynamic>) onPicked;

  @override
  State<_ExercisePickerSheet> createState() => _ExercisePickerSheetState();
}

class _ExercisePickerSheetState extends State<_ExercisePickerSheet> {
  String _query = '';

  List<Map<String, dynamic>> get _filtered {
    if (_query.isEmpty) return widget.exercises;
    final q = _query.toLowerCase();
    return widget.exercises
        .where((e) =>
            (e['name'] ?? '').toString().toLowerCase().contains(q) ||
            (e['muscle_group'] ?? '').toString().toLowerCase().contains(q))
        .toList();
  }

  @override
  Widget build(BuildContext context) {
    return DraggableScrollableSheet(
      initialChildSize: 0.75,
      minChildSize: 0.4,
      maxChildSize: 0.95,
      expand: false,
      builder: (_, scrollController) {
        return Padding(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // ── Handle ────────────────────────────────────────────────────
              Center(
                child: Container(
                  width: 40,
                  height: 4,
                  decoration: BoxDecoration(
                    color: Colors.grey[300],
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
              ),
              const SizedBox(height: 12),

              // ── Title ─────────────────────────────────────────────────────
              const Text(
                'Pick an exercise',
                style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 10),

              // ── Search field ──────────────────────────────────────────────
              TextField(
                autofocus: true,
                decoration: InputDecoration(
                  hintText: 'Search by name or muscle group…',
                  prefixIcon: const Icon(Icons.search),
                  border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(10)),
                  contentPadding:
                      const EdgeInsets.symmetric(vertical: 8, horizontal: 12),
                ),
                onChanged: (v) => setState(() => _query = v),
              ),
              const SizedBox(height: 8),

              // ── Results ───────────────────────────────────────────────────
              Expanded(
                child: _filtered.isEmpty
                    ? const Center(child: Text('No exercises found.'))
                    : ListView.separated(
                        controller: scrollController,
                        itemCount: _filtered.length,
                        separatorBuilder: (_, __) =>
                            const Divider(height: 1),
                        itemBuilder: (_, i) {
                          final ex = _filtered[i];
                          final name =
                              ex['name']?.toString() ?? 'Unknown';
                          final group =
                              ex['muscle_group']?.toString() ?? '';
                          final tier =
                              ex['exercise_tier']?.toString() ?? '';
                          final thumb =
                              ex['thumbnail_url']?.toString() ?? '';

                          return ListTile(
                            leading: thumb.isNotEmpty
                                ? ClipRRect(
                                    borderRadius: BorderRadius.circular(6),
                                    child: Image.network(
                                      thumb,
                                      width: 48,
                                      height: 48,
                                      fit: BoxFit.cover,
                                      errorBuilder: (_, __, ___) =>
                                          const Icon(Icons.fitness_center,
                                              size: 40),
                                    ),
                                  )
                                : const Icon(Icons.fitness_center, size: 40),
                            title: Text(name),
                            subtitle: Text(
                              [
                                if (group.isNotEmpty) group,
                                if (tier.isNotEmpty) tier,
                              ].join(' · '),
                              style: const TextStyle(
                                  fontSize: 12, color: Colors.grey),
                            ),
                            onTap: () {
                              widget.onPicked(ex);
                              Navigator.of(context).pop();
                            },
                          );
                        },
                      ),
              ),
            ],
          ),
        );
      },
    );
  }
}