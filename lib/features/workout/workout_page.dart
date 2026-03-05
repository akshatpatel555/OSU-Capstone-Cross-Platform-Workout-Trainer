// lib/features/workout/workout_page.dart
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:personal_trainer_app/features/workout/services/workout_api.dart';
import 'package:personal_trainer_app/features/workout/services/workout_provider.dart';
import 'package:personal_trainer_app/features/workout/models/workout_state_models.dart';
import 'package:personal_trainer_app/features/shared/widgets/exercise_card.dart';
import 'package:personal_trainer_app/features/shared/services/current_user_provider.dart';

class WorkoutPage extends StatefulWidget {
  const WorkoutPage({super.key});

  @override
  State<WorkoutPage> createState() => _WorkoutPageState();
}

class _WorkoutPageState extends State<WorkoutPage> {
  bool _isLoading = false;
  late final PageController _pageController;

  @override
  void initState() {
    super.initState();
    final savedIndex = context.read<WorkoutProvider>().currentExerciseIndex;
    _pageController = PageController(initialPage: savedIndex);
  }

  @override
  void dispose() {
    _pageController.dispose();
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
    context.read<WorkoutProvider>().startWorkout();
    if (_pageController.hasClients) {
      _pageController.jumpToPage(0);
    }
  }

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

      if (mongoUserId == null || mongoUserId.trim().isEmpty || payload == null) {
        // If we can't store, still end the workout UI cleanly.
        context.read<WorkoutProvider>().finishWorkout();
        return;
      }

      await WorkoutApiService.completeWorkout(
        userId: mongoUserId.trim(),
        workoutPayload: payload,
      );

      context.read<WorkoutProvider>().finishWorkout();
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  // void _finishWorkout() {
  //   context.read<WorkoutProvider>().finishWorkout();
  // }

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
              const Text(
                'No workout generated yet',
                style: TextStyle(fontSize: 18),
              ),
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
                    Text(
                      'Exercises (${exercises.length})',
                      style: const TextStyle(fontWeight: FontWeight.bold),
                    ),
                    const Divider(),
                    SizedBox(
                      height: 200,
                      child: ListView.builder(
                        itemCount: exercises.length,
                        itemBuilder: (context, index) {
                          final exercise = exercises[index];
                          final thumb = (exercise.data['thumbnail_url'] ??
                                  exercise.data['thumbnailUrl'] ??
                                  exercise.data['thumbnail'] ??
                                  '')
                              .toString()
                              .trim();

                          return ExerciseCard(
                            title: "${index + 1}. ${exercise.name}",
                            thumbnailUrl: thumb.isEmpty ? null : thumb,
                            onTap: () =>
                                debugPrint('Tapped exercise: ${exercise.name}'),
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
            onPressed: _startWorkout,
            style: ElevatedButton.styleFrom(
              padding: const EdgeInsets.symmetric(horizontal: 50, vertical: 15),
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
              children: [
                ...List.generate(
                    exercise.sets.length,
                    (setIndex) => _buildSetRow(exerciseIndex, setIndex)),
              ],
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
    final setNum = setIndex + 1;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8.0),
      child: Row(
        children: [
          Expanded(
            flex: 1,
            child: CircleAvatar(
              radius: 15,
              backgroundColor: Colors.blueAccent.withOpacity(0.1),
              child: Text("$setNum", style: const TextStyle(fontSize: 12)),
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            flex: 2,
            child: TextField(
              keyboardType: TextInputType.number,
              textAlign: TextAlign.center,
              decoration: InputDecoration(
                hintText: "0",
                contentPadding: const EdgeInsets.symmetric(vertical: 10),
                border:
                    OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
              ),
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            flex: 2,
            child: TextField(
              keyboardType: TextInputType.number,
              textAlign: TextAlign.center,
              decoration: InputDecoration(
                hintText: "0",
                contentPadding: const EdgeInsets.symmetric(vertical: 10),
                border:
                    OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
              ),
            ),
          ),
        ],
      ),
    );
  }
}