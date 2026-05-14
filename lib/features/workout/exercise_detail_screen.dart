// lib/features/workout/exercise_detail_screen.dart
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:personal_trainer_app/features/home/home_shell.dart';
import 'package:personal_trainer_app/features/workout/services/workout_provider.dart';
import 'package:personal_trainer_app/features/workout/models/workout_state_models.dart';
import 'package:personal_trainer_app/features/workout/workout_complete_screen.dart';

class ExerciseDetailScreen extends StatelessWidget {
  const ExerciseDetailScreen({
    super.key,
    required this.exerciseIndex,
    this.onFinish,
  });

  /// Index into WorkoutProvider.exercises — drives all state reads/writes.
  final int exerciseIndex;

  /// Called when the user completes the last exercise.
  /// Typically wired to WorkoutPage._completeAndFinishWorkout so that
  /// the complete API call and next-workout generation happen regardless
  /// of which UI flow the user is in.
  final Future<void> Function()? onFinish;

  @override
  Widget build(BuildContext context) {
    return Consumer<WorkoutProvider>(
      builder: (context, provider, _) {
        final exercises = provider.exercises;
        WidgetsBinding.instance.addPostFrameCallback((_) {
    provider.setCurrentExercise(exerciseIndex);
  });

        if (exerciseIndex >= exercises.length) {
          return const Scaffold(
            body: Center(child: Text('Exercise not found')),
          );
        }

        final exerciseState = exercises[exerciseIndex];
        final totalExercises = exercises.length;

        return Scaffold(
          backgroundColor: const Color(0xFFF5F7F5),
          appBar: AppBar(
            backgroundColor: const Color.fromARGB(255, 52, 151, 61),
            foregroundColor: Colors.white,
            title: Text(
              'Exercise ${exerciseIndex + 1} of $totalExercises',
              style: const TextStyle(fontSize: 16),
            ),
            elevation: 0,
            actions: [
              TextButton(
                onPressed: () {
                  homeShellKey.currentState?.switchToWorkoutTab();
                  Navigator.popUntil(context, (route) => route.isFirst);
                },
                child: const Text(
                  'Overview',
                  style: TextStyle(color: Colors.white),
                ),
              ),
            ],
          ),
          body: SingleChildScrollView(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _buildHeroSection(exerciseState),
                _buildInfoSection(context, exerciseState),
                _buildLoggingSection(context, provider, exerciseState),
                const SizedBox(height: 100),
              ],
            ),
          ),
          bottomNavigationBar: _buildBottomBar(
            context,
            provider,
            exerciseState,
            totalExercises,
          ),
        );
      },
    );
  }

  Widget _buildHeroSection(ExerciseState exerciseState) {
    final thumbUrl =
        (exerciseState.data['thumbnail_url'] ??
                exerciseState.data['thumbnailUrl'] ??
                exerciseState.data['thumbnail'] ??
                '')
            .toString()
            .trim();
    final hasThumb = thumbUrl.isNotEmpty;

    return Container(
      width: double.infinity,
      height: 220,
      color: const Color.fromARGB(255, 40, 120, 48),
      child: hasThumb
          ? Image.network(
              thumbUrl,
              fit: BoxFit.cover,
              errorBuilder: (_, __, ___) => _heroPlaceholder(),
            )
          : _heroPlaceholder(),
    );
  }

  Widget _heroPlaceholder() {
    return const Center(
      child: Icon(Icons.fitness_center, size: 80, color: Colors.white24),
    );
  }

  Widget _buildInfoSection(BuildContext context, ExerciseState exerciseState) {
    final category = exerciseState.category.toUpperCase();
    final targetSets = (exerciseState.data['sets'] as num?)?.toInt() ?? 3;
    final targetReps = exerciseState.data['reps']?.toString() ?? '10';
    final description =
        (exerciseState.data['description'] ??
                exerciseState.data['instructions'] ??
                '')
            .toString();

    return Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (category.isNotEmpty)
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              decoration: BoxDecoration(
                color: const Color.fromARGB(255, 52, 151, 61).withOpacity(0.12),
                borderRadius: BorderRadius.circular(20),
              ),
              child: Text(
                category,
                style: const TextStyle(
                  color: Color.fromARGB(255, 52, 151, 61),
                  fontWeight: FontWeight.bold,
                  fontSize: 12,
                  letterSpacing: 1.2,
                ),
              ),
            ),
          const SizedBox(height: 8),
          Text(
            exerciseState.name,
            style: const TextStyle(
              fontSize: 26,
              fontWeight: FontWeight.bold,
              color: Color(0xFF1A1A1A),
            ),
          ),
          const SizedBox(height: 16),
          Row(
            children: [
              _statChip(Icons.repeat, '$targetSets Sets'),
              const SizedBox(width: 12),
              _statChip(Icons.fitness_center, '$targetReps Reps'),
            ],
          ),
          if (description.isNotEmpty) ...[
            const SizedBox(height: 20),
            const Text(
              'Instructions',
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.bold,
                color: Color(0xFF1A1A1A),
              ),
            ),
            const SizedBox(height: 8),
            Text(
              description,
              style: TextStyle(
                fontSize: 14,
                color: Colors.grey[700],
                height: 1.6,
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _statChip(IconData icon, String label) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.06),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Row(
        children: [
          Icon(icon, size: 16, color: const Color.fromARGB(255, 52, 151, 61)),
          const SizedBox(width: 6),
          Text(
            label,
            style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
          ),
        ],
      ),
    );
  }

  Widget _buildLoggingSection(
    BuildContext context,
    WorkoutProvider provider,
    ExerciseState exerciseState,
  ) {
    final sets = exerciseState.sets;
    final targetReps = exerciseState.data['reps']?.toString() ?? '10';

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Log Your Sets',
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.bold,
              color: Color(0xFF1A1A1A),
            ),
          ),
          const SizedBox(height: 12),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 4),
            child: Row(
              children: [
                const SizedBox(width: 40),
                Expanded(
                  child: Text(
                    'WEIGHT (lbs)',
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      color: Colors.grey[500],
                      letterSpacing: 0.8,
                    ),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    'REPS',
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      color: Colors.grey[500],
                      letterSpacing: 0.8,
                    ),
                  ),
                ),
                const SizedBox(width: 40),
              ],
            ),
          ),
          ...sets.asMap().entries.map(
            (entry) => _SetRow(
              setIndex: entry.key,
              loggedSet: entry.value,
              targetReps: targetReps,
              exerciseIndex: exerciseIndex,
              provider: provider,
              onDelete: sets.length > 1
                  ? () => provider.removeSet(exerciseIndex, entry.key)
                  : null,
            ),
          ),
          const SizedBox(height: 4),
          TextButton.icon(
            onPressed: () => provider.addSet(exerciseIndex),
            icon: const Icon(Icons.add, size: 16),
            label: const Text('Add Set'),
            style: TextButton.styleFrom(
              foregroundColor: const Color.fromARGB(255, 52, 151, 61),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildBottomBar(
    BuildContext context,
    WorkoutProvider provider,
    ExerciseState exerciseState,
    int totalExercises,
  ) {
    final allLogged = exerciseState.isFullyLogged;
    final hasAnyEntry = exerciseState.sets.any(
      (set) => set.weight != null || set.reps != null,
    );
    final isLast = exerciseIndex == totalExercises - 1;

    return Container(
      padding: const EdgeInsets.fromLTRB(20, 12, 20, 24),
      decoration: BoxDecoration(
        color: Colors.white,
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.06),
            blurRadius: 12,
            offset: const Offset(0, -4),
          ),
        ],
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (totalExercises > 1) ...[
            LinearProgressIndicator(
              value: (exerciseIndex + (allLogged ? 1 : 0)) / totalExercises,
              backgroundColor: Colors.grey[200],
              color: const Color.fromARGB(255, 52, 151, 61),
              minHeight: 4,
              borderRadius: BorderRadius.circular(4),
            ),
            const SizedBox(height: 12),
          ],
          Row(
            children: [
              Expanded(
                child: OutlinedButton(
                  onPressed: exerciseIndex > 0
                      ? () {
                          Navigator.pushReplacement(
                            context,
                            MaterialPageRoute(
                              builder: (_) => ExerciseDetailScreen(
                                exerciseIndex: exerciseIndex - 1,
                                onFinish: onFinish,
                              ),
                            ),
                          );
                        }
                      : null,
                  style: OutlinedButton.styleFrom(
                    foregroundColor: exerciseIndex > 0
                        ? const Color.fromARGB(255, 52, 151, 61)
                        : Colors.grey,
                    side: BorderSide(
                      color: exerciseIndex > 0
                          ? const Color.fromARGB(255, 52, 151, 61)
                          : Colors.grey[300]!,
                    ),
                    disabledForegroundColor: Colors.grey,
                    minimumSize: const Size(double.infinity, 52),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(14),
                    ),
                  ),
                  child: const Text(
                    '← Back',
                    style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                flex: 2,
                child: ElevatedButton(
                  onPressed: () async {
                    if (isLast) {
                      await onFinish?.call();
                      if (context.mounted) {
                        Navigator.pushReplacement(
                          context,
                          MaterialPageRoute(
                            builder: (_) => const WorkoutCompleteScreen(),
                          ),
                        );
                      }
                    } else {
                      Navigator.pushReplacement(
                        context,
                        MaterialPageRoute(
                          builder: (_) => ExerciseDetailScreen(
                            exerciseIndex: exerciseIndex + 1,
                            onFinish: onFinish,
                          ),
                        ),
                      );
                    }
                  },
                  style: ElevatedButton.styleFrom(
                    backgroundColor: isLast
                        ? Colors.green
                        : const Color.fromARGB(255, 52, 151, 61),
                    foregroundColor: Colors.white,
                    disabledBackgroundColor: Colors.grey[300],
                    minimumSize: const Size(double.infinity, 52),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(14),
                    ),
                    elevation: 0,
                  ),
                  child: Text(
                    allLogged
                        ? (isLast ? 'Finish Workout 🎉' : 'Next Exercise →')
                        : (isLast
                              ? 'Finish Workout 🎉'
                              : (hasAnyEntry
                                    ? 'Next Exercise →'
                                    : 'Skip Exercise →')),
                    style: const TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

// ─── Individual set row ───────────────────────────────────────────────────────

class _SetRow extends StatefulWidget {
  const _SetRow({
    required this.setIndex,
    required this.loggedSet,
    required this.targetReps,
    required this.exerciseIndex,
    required this.provider,
    this.onDelete,
  });

  final int setIndex;
  final LoggedSet loggedSet;
  final String targetReps;
  final int exerciseIndex;
  final WorkoutProvider provider;
  final VoidCallback? onDelete;

  @override
  State<_SetRow> createState() => _SetRowState();
}

class _SetRowState extends State<_SetRow> {
  late final TextEditingController _weightCtrl;
  late final TextEditingController _repsCtrl;
  late final FocusNode _repsFocusNode;

  @override
  void initState() {
    super.initState();
    _weightCtrl = TextEditingController(
      text: widget.loggedSet.weight?.toString() ?? '',
    );
    _repsCtrl = TextEditingController(
      text: widget.loggedSet.reps?.toString() ?? '',
    );
    _repsFocusNode = FocusNode()
      ..addListener(() {
        if (!_repsFocusNode.hasFocus) {
          _commitToProvider();
          _attemptAutoComplete();
        }
      });
  }

  @override
  void dispose() {
    _weightCtrl.dispose();
    _repsCtrl.dispose();
    _repsFocusNode.dispose();
    super.dispose();
  }

  void _commitToProvider() {
    final weight = double.tryParse(_weightCtrl.text);
    final reps = int.tryParse(_repsCtrl.text);
    widget.provider.updateSet(
      widget.exerciseIndex,
      widget.setIndex,
      weight: weight,
      reps: reps,
    );
  }

  void _attemptAutoComplete() {
    final weight = double.tryParse(_weightCtrl.text);
    final reps = int.tryParse(_repsCtrl.text);
    final shouldBeComplete = weight != null && reps != null;
    final isCurrentlyComplete = widget.loggedSet.isCompleted;

    if (shouldBeComplete && !isCurrentlyComplete) {
      widget.provider.toggleSetComplete(widget.exerciseIndex, widget.setIndex);
    } else if (!shouldBeComplete && isCurrentlyComplete) {
      widget.provider.toggleSetComplete(widget.exerciseIndex, widget.setIndex);
    }
  }

  @override
  Widget build(BuildContext context) {
    final isCompleted = widget.loggedSet.isCompleted;

    return AnimatedContainer(
      duration: const Duration(milliseconds: 200),
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 4),
      decoration: BoxDecoration(
        color: isCompleted
            ? const Color.fromARGB(255, 52, 151, 61).withOpacity(0.06)
            : Colors.transparent,
        borderRadius: BorderRadius.circular(10),
      ),
      child: Row(
        children: [
          SizedBox(
            width: 40,
            child: CircleAvatar(
              radius: 16,
              backgroundColor: isCompleted
                  ? const Color.fromARGB(255, 52, 151, 61)
                  : const Color.fromARGB(255, 52, 151, 61).withOpacity(0.12),
              child: Text(
                '${widget.setIndex + 1}',
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.bold,
                  color: isCompleted
                      ? Colors.white
                      : const Color.fromARGB(255, 52, 151, 61),
                ),
              ),
            ),
          ),
          Expanded(
            child: TextField(
              controller: _weightCtrl,
              keyboardType: const TextInputType.numberWithOptions(
                decimal: true,
              ),
              textInputAction: TextInputAction.next,
              textAlign: TextAlign.center,
              enabled: !isCompleted,
              onChanged: (_) => _commitToProvider(),
              onEditingComplete: () {
                _commitToProvider();
                _attemptAutoComplete();
                FocusScope.of(context).nextFocus();
              },
              onSubmitted: (_) {
                _commitToProvider();
                _attemptAutoComplete();
              },
              decoration: _inputDecoration('0'),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: TextField(
              controller: _repsCtrl,
              focusNode: _repsFocusNode,
              keyboardType: TextInputType.number,
              textInputAction: TextInputAction.done,
              textAlign: TextAlign.center,
              enabled: !isCompleted,
              onChanged: (_) => _commitToProvider(),
              onEditingComplete: () {
                _commitToProvider();
                _attemptAutoComplete();
              },
              onSubmitted: (_) {
                _commitToProvider();
                _attemptAutoComplete();
              },
              decoration: _inputDecoration(widget.targetReps),
            ),
          ),
          SizedBox(
            width: widget.onDelete != null ? 60 : 40,
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(
                  isCompleted ? Icons.check_circle : Icons.radio_button_unchecked,
                  color: isCompleted
                      ? const Color.fromARGB(255, 52, 151, 61)
                      : Colors.grey[300],
                  size: 22,
                ),
                if (widget.onDelete != null)
                  GestureDetector(
                    onTap: widget.onDelete,
                    child: const Padding(
                      padding: EdgeInsets.only(left: 4),
                      child: Icon(
                        Icons.remove_circle_outline,
                        color: Colors.redAccent,
                        size: 18,
                      ),
                    ),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  InputDecoration _inputDecoration(String hint) {
    return InputDecoration(
      hintText: hint,
      hintStyle: TextStyle(color: Colors.grey[400]),
      filled: true,
      fillColor: Colors.white,
      contentPadding: const EdgeInsets.symmetric(vertical: 12),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: BorderSide(color: Colors.grey[200]!),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: BorderSide(color: Colors.grey[200]!),
      ),
      disabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: BorderSide(color: Colors.grey[100]!),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(10),
        borderSide: const BorderSide(color: Color.fromARGB(255, 52, 151, 61)),
      ),
    );
  }
}
