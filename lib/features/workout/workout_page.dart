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

  @override
  void initState() {
    super.initState();
  }

  @override
  void dispose() {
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
    }
    setState(() => _isLoading = false);
  }

  void _startWorkout() {
    final provider = context.read<WorkoutProvider>();
    provider.startWorkout();
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => ExerciseDetailScreen(
          exerciseIndex: 0,
          onFinish: _completeAndFinishWorkout,
        ),
      ),
    );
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

      final next = await WorkoutApiService.generateWorkout({
        'user_id': mongoUserId.trim(),
      });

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

  // ─── Build ────────────────────────────────────────────────────────────────

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<WorkoutProvider>();
    final active = provider.activeWorkout;

    if (active == null) {
      return Scaffold(
        appBar: AppBar(
          title: const Text("Workout"),
          centerTitle: true,
        ),
        // ── UI: match green background from WelcomePage ──
        body: Container(
          color: Theme.of(context).colorScheme.primaryContainer,
          child: Center(
            child: Padding(
              padding: const EdgeInsets.all(24),
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Container(
                    padding: const EdgeInsets.all(24),
                    decoration: BoxDecoration(
                      color: Colors.blue.withOpacity(0.1),
                      shape: BoxShape.circle,
                    ),
                    child: const Icon(
                      Icons.fitness_center,
                      size: 64,
                      color: Colors.blue,
                    ),
                  ),
                  const SizedBox(height: 24),
                  const Text(
                    'No workout generated yet',
                    style: TextStyle(
                      fontSize: 20,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    'Generate your first workout to get started',
                    style: TextStyle(
                      fontSize: 14,
                      color: Colors.grey[600],
                    ),
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 32),
                  SizedBox(
                    width: double.infinity,
                    height: 56,
                    child: ElevatedButton.icon(
                      onPressed: _isLoading ? null : _generateWorkout,
                      icon: _isLoading
                          ? const SizedBox(
                              width: 20,
                              height: 20,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: Colors.white,
                              ),
                            )
                          : const Icon(Icons.play_arrow),
                      label: Text(
                        _isLoading ? 'Generating...' : 'Generate Workout',
                        style: const TextStyle(fontSize: 16),
                      ),
                      style: ElevatedButton.styleFrom(
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      );
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text("Workout Ready"),
        centerTitle: true,
        backgroundColor: const Color.fromARGB(255, 52, 151, 61),
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            tooltip: 'Regenerate workout',
            onPressed: _isLoading ? null : _regenerateWorkout,
          ),
        ],
      ),
      body: _buildStartView(active),
    );
  }

  // ─── Overview / start view ────────────────────────────────────────────────

  Widget _buildStartView(ActiveWorkout active) {
    final exercises = active.exercises;
    final meta = active.workoutMeta;

    // ── UI: wrap in green background to match WelcomePage ──
    return Container(
      color: Theme.of(context).colorScheme.primaryContainer,
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const SizedBox(height: 20),

            // ── UI: centered workout type header (unchanged structure) ──
            Center(
              child: Column(
                children: [
                  Container(
                    padding: const EdgeInsets.all(20),
                    decoration: BoxDecoration(
                      color: Colors.green.withOpacity(0.1),
                      shape: BoxShape.circle,
                    ),
                    child: const Icon(
                      Icons.fitness_center,
                      size: 60,
                      color: Colors.green,
                    ),
                  ),
                  const SizedBox(height: 16),
                  Text(
                    meta['workout_type']?.toString().toUpperCase() ?? "WORKOUT",
                    style: const TextStyle(
                      fontSize: 28,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      _InfoChip(
                        icon: Icons.timer,
                        label: '${meta['duration']} min',
                      ),
                      const SizedBox(width: 12),
                      _InfoChip(
                        icon: Icons.format_list_numbered,
                        label: '${exercises.length} Exercises',
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 32),

            // ── UI: section header sits directly on green background,
            //        matching "Recent Activity" header style on WelcomePage ──
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  'Exercises (${exercises.length})',
                  style: Theme.of(context).textTheme.titleLarge?.copyWith(
                        fontWeight: FontWeight.bold,
                      ),
                ),
                TextButton.icon(
                  onPressed: () => _openExercisePicker(),
                  icon: const Icon(Icons.add, size: 18),
                  label: const Text('Add'),
                  style: TextButton.styleFrom(
                    foregroundColor: Colors.blue,
                    padding: const EdgeInsets.symmetric(
                      horizontal: 8,
                      vertical: 4,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),

            // ── Exercise list ─────────────────────────────────────────────
            if (exercises.isEmpty)
              Card(
                elevation: 0,
                color: Colors.grey[100],
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Padding(
                  padding: const EdgeInsets.symmetric(vertical: 24),
                  child: Center(
                    child: Column(
                      children: [
                        Icon(Icons.add_circle_outline,
                            size: 40, color: Colors.grey[400]),
                        const SizedBox(height: 8),
                        Text(
                          'No exercises — tap Add to get started.',
                          style: TextStyle(color: Colors.grey[600]),
                        ),
                      ],
                    ),
                  ),
                ),
              )
            else
              ListView.builder(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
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
                    onSwap: () => _openExercisePicker(swapIndex: index),
                    onDelete: () => _deleteExercise(index, exercise.name),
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

            const SizedBox(height: 24),
            SizedBox(
              width: double.infinity,
              height: 56,
              child: ElevatedButton.icon(
                onPressed: exercises.isEmpty ? null : _startWorkout,
                icon: const Icon(Icons.play_arrow),
                label: const Text(
                  'START WORKOUT',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                ),
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color.fromARGB(255, 52, 151, 61),
                  foregroundColor: Colors.white,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
              ),
            ),
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                OutlinedButton(
                  onPressed: _isLoading ? null : _skipWorkout,
                  style: OutlinedButton.styleFrom(
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(8),
                    ),
                  ),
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
                  style: TextButton.styleFrom(
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(8),
                    ),
                  ),
                  child: const Text("Regenerate"),
                ),
              ],
            ),
            const SizedBox(height: 20),
          ],
        ),
      ),
    );
  }
}

// =============================================================================
// _InfoChip - Small info chip widget for displaying workout metadata
// =============================================================================
class _InfoChip extends StatelessWidget {
  const _InfoChip({
    required this.icon,
    required this.label,
  });

  final IconData icon;
  final String label;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      decoration: BoxDecoration(
        color: Colors.grey[200],
        borderRadius: BorderRadius.circular(20),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 16, color: Colors.grey[700]),
          const SizedBox(width: 4),
          Text(
            label,
            style: TextStyle(
              color: Colors.grey[700],
              fontSize: 13,
              fontWeight: FontWeight.w500,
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
// ── UI: each row is now its own rounded card matching WelcomePage card style ──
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
      padding: const EdgeInsets.only(bottom: 12),
      child: Card(
        elevation: 0,
        color: Colors.grey[100],
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(12),
        ),
        child: InkWell(
          borderRadius: BorderRadius.circular(12),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
            child: Row(
              children: [
                // Thumbnail or placeholder
                ClipRRect(
                  borderRadius: BorderRadius.circular(8),
                  child: thumbnailUrl != null
                      ? Image.network(
                          thumbnailUrl!,
                          width: 52,
                          height: 52,
                          fit: BoxFit.cover,
                          errorBuilder: (_, __, ___) => _placeholder(),
                        )
                      : _placeholder(),
                ),
                const SizedBox(width: 12),
                // Exercise name
                Expanded(
                  child: Text(
                    '${index + 1}. ${exercise.name}',
                    style: const TextStyle(
                      fontWeight: FontWeight.w600,
                      fontSize: 15,
                    ),
                  ),
                ),
                // Chevron
                Icon(Icons.chevron_right, color: Colors.grey[500]),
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
          ),
        ),
      ),
    );
  }

  Widget _placeholder() {
    return Container(
      width: 52,
      height: 52,
      decoration: BoxDecoration(
        color: Colors.grey[300],
        borderRadius: BorderRadius.circular(8),
      ),
      child: Icon(Icons.fitness_center, color: Colors.grey[600], size: 28),
    );
  }
}

// =============================================================================
// _ExercisePickerSheet
// Bottom sheet that lists all available exercises with a search filter.
// Calls [onPicked] with the selected exercise map and dismisses itself.
// =============================================================================
class _ExercisePickerSheet extends StatefulWidget {
  const _ExercisePickerSheet({required this.exercises, required this.onPicked});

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
        .where(
          (e) =>
              (e['name'] ?? '').toString().toLowerCase().contains(q) ||
              (e['muscle_group'] ?? '').toString().toLowerCase().contains(q),
        )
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
                    borderRadius: BorderRadius.circular(10),
                  ),
                  contentPadding: const EdgeInsets.symmetric(
                    vertical: 8,
                    horizontal: 12,
                  ),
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
                        separatorBuilder: (_, __) => const Divider(height: 1),
                        itemBuilder: (_, i) {
                          final ex = _filtered[i];
                          final name = ex['name']?.toString() ?? 'Unknown';
                          final group = ex['muscle_group']?.toString() ?? '';
                          final tier = ex['exercise_tier']?.toString() ?? '';
                          final thumb = ex['thumbnail_url']?.toString() ?? '';

                          return ListTile(
                            leading: thumb.isNotEmpty
                                ? ClipRRect(
                                    borderRadius: BorderRadius.circular(6),
                                    child: Image.network(
                                      thumb,
                                      width: 48,
                                      height: 48,
                                      fit: BoxFit.cover,
                                      errorBuilder: (_, __, ___) => const Icon(
                                        Icons.fitness_center,
                                        size: 40,
                                      ),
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
                                fontSize: 12,
                                color: Colors.grey,
                              ),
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