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

  Future<void> _regenerateWorkout() async {
    setState(() => _isLoading = true);
    final provider = context.read<WorkoutProvider>();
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

  Future<void> _openExercisePicker({int? swapIndex}) async {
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
        onPicked: (exerciseMap) async {
          final userId =
              context.read<CurrentUserProvider>().mongoUserId ?? '';
          final enriched =
              await WorkoutApiService.prescribeExercise(userId, exerciseMap);
          if (!mounted) return;
          final provider = context.read<WorkoutProvider>();
          if (swapIndex != null) {
            provider.replaceExercise(swapIndex, enriched);
          } else {
            provider.addExercise(enriched);
          }
        },
      ),
    );
  }

  // ─── Delete with undo snackbar ────────────────────────────────────────────

  void _deleteExercise(int index, String name) {
    final provider = context.read<WorkoutProvider>();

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
              final p = context.read<WorkoutProvider>();
              p.addExercise(removedData);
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
        'logged_exercises': loggedExercises,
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

      // Navigate first so complete screen reads the finished workout stats
      Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => const WorkoutCompleteScreen()),
      );

      // Delay next workout load until after complete screen has built
      Future.delayed(const Duration(milliseconds: 100), () {
        if (!mounted) return;
        if (next != null && next['status'] == 'success') {
          context.read<WorkoutProvider>().setWorkout(next['workout']);
        } else {
          context.read<WorkoutProvider>().clearWorkout();
        }
      });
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
        body: Center(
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
    final isInProgress = active.status == WorkoutStatus.inProgress;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          const SizedBox(height: 20),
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
          const SizedBox(height: 32),

          // Exercise list card
          Card(
            elevation: 0,
            color: Colors.grey[50],
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(12),
            ),
            child: Padding(
              padding: const EdgeInsets.all(16),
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
                  const Divider(),

                  // ── Exercise list ────────────────────────────────────────
                  if (exercises.isEmpty)
                    Padding(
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
                    )
                  else
                    ListView.builder(
                      shrinkWrap: true,
                      physics: const NeverScrollableScrollPhysics(),
                      itemCount: exercises.length,
                      itemBuilder: (context, index) {
                        final exercise = exercises[index];
                        final thumb =
                            (exercise.data['thumbnail_url'] ??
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
                          onTap: () {
                            final provider = context.read<WorkoutProvider>();
                            if (provider.activeWorkout?.status != WorkoutStatus.inProgress) {
                              provider.startWorkout();
                            }
                            Navigator.push(
                              context,
                              MaterialPageRoute(
                                builder: (_) => ExerciseDetailScreen(
                                  exerciseIndex: index,
                                  onFinish: _completeAndFinishWorkout,
                                ),
                              ),
                            );
                          },
                        );
                      },
                    ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 24),

          // ── Start / Resume button ─────────────────────────────────────
          SizedBox(
            width: double.infinity,
            height: 56,
            child: isInProgress
                ? ElevatedButton.icon(
                    onPressed: exercises.isEmpty ? null : () {
                    final provider = context.read<WorkoutProvider>();
                    final resumeIndex = provider.exercises
                        .indexWhere((ex) => !ex.isFullyLogged);
                    final targetIndex = resumeIndex == -1
                        ? provider.exercises.length - 1
                        : resumeIndex;
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (_) => ExerciseDetailScreen(
                          exerciseIndex: targetIndex,
                          onFinish: _completeAndFinishWorkout,
    ),
  ),
);
                    },
                    icon: const Icon(Icons.play_arrow),
                    label: const Text(
                      'RESUME WORKOUT',
                      style: TextStyle(
                          fontSize: 16, fontWeight: FontWeight.bold),
                    ),
                    style: ElevatedButton.styleFrom(
                      backgroundColor:
                          const Color.fromARGB(255, 52, 151, 61),
                      foregroundColor: Colors.white,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                  )
                : ElevatedButton.icon(
                    onPressed: exercises.isEmpty ? null : _startWorkout,
                    icon: const Icon(Icons.play_arrow),
                    label: const Text(
                      'START WORKOUT',
                      style: TextStyle(
                          fontSize: 16, fontWeight: FontWeight.bold),
                    ),
                    style: ElevatedButton.styleFrom(
                      backgroundColor:
                          const Color.fromARGB(255, 52, 151, 61),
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
                onPressed: _isLoading || isInProgress ? null : _skipWorkout,
                style: OutlinedButton.styleFrom(
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(8),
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
              const SizedBox(width: 12),
              TextButton(
                onPressed: _isLoading ? null : (isInProgress ? _completeAndFinishWorkout : _regenerateWorkout),
                style: TextButton.styleFrom(
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
                child: Text(isInProgress ? "Complete Workout" : "Regenerate"),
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
    final isLogged = exercise.isFullyLogged;

    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 2),
      child: Row(
        children: [
          Expanded(
            child: Container(
              decoration: isLogged
                  ? BoxDecoration(
                      borderRadius: BorderRadius.circular(12),
                      color: const Color.fromARGB(255, 52, 151, 61).withOpacity(0.5),
                    )
                  : null,
              child: ExerciseCard(
                title: "${index + 1}. ${exercise.name}",
                thumbnailUrl: thumbnailUrl,
                onTap: onTap,
              ),
            ),
          ),
          if (isLogged)
            const Padding(
              padding: EdgeInsets.only(right: 4),
              child: Icon(
                Icons.check_circle,
                color: Color.fromARGB(255, 52, 151, 61),
                size: 22,
              ),
            ),
          IconButton(
            tooltip: 'Swap exercise',
            icon: const Icon(Icons.swap_horiz, color: Colors.blueAccent),
            onPressed: onSwap,
            visualDensity: VisualDensity.compact,
          ),
          IconButton(
            tooltip: 'Remove exercise',
            icon: const Icon(Icons.delete_outline, color: Colors.redAccent),
            onPressed: onDelete,
            visualDensity: VisualDensity.compact,
          ),
        ],
      ),
      child: Icon(Icons.fitness_center, color: Colors.grey[600], size: 28),
    );
  }
}

// =============================================================================
// _ExercisePickerSheet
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
              const Text(
                'Pick an exercise',
                style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 10),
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