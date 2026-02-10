import 'package:flutter/material.dart';
import 'dart:convert';
import 'package:provider/provider.dart';
import 'package:personal_trainer_app/features/shared/services/workout_api.dart';
import 'package:personal_trainer_app/features/shared/services/workout_provider.dart';

class StartWorkoutScreen extends StatefulWidget {
  const StartWorkoutScreen({super.key});

  @override
  State<StartWorkoutScreen> createState() => _StartWorkoutScreenState();
}

class _StartWorkoutScreenState extends State<StartWorkoutScreen> {
  bool _isLoading = false;

  // ============================================================================
  // Test User Data
  // ============================================================================
  // Hardcoded test data that matches our MongoDB schema field names.
  // This will be replaced with real user data fetched from the database.

  final Map<String, dynamic> testUserData = {
    "user_id": "697a88311c0134d52db51bfa",
  };

  // ============================================================================
  // Generate Workout
  // ============================================================================
  // Calls the backend API to generate a workout based on user data.
  // On success, stores the result in WorkoutProvider so it persists across tabs.
  // The Provider notifies listeners which triggers a rebuild to show the workout UI.
  Future<void> _generateWorkout() async {
    setState(() => _isLoading = true);

    // Call the FastAPI backend - this hits POST /workout/generate
    final result = await WorkoutApiService.generateWorkout(testUserData);

    if (result != null && result['status'] == 'success') {
      // Store in Provider so it survives tab switches and is accessible app-wide
      if (mounted) {
        context.read<WorkoutProvider>().setWorkout(result['workout']);
      }
      setState(() => _isLoading = false);
    } else {
      setState(() => _isLoading = false);
    }
  }

  Future<void> _skipWorkout() async {
    setState(() => _isLoading = true);

    // Get current program day from the workout data
    final workoutProvider = context.read<WorkoutProvider>();
    final currentData = workoutProvider.currentWorkout;
    final currentDay = currentData?['program_day'] ?? 1;

    // Call skip endpoint with current day
    final result = await WorkoutApiService.skipWorkout(
      testUserData['user_id'],
      currentDay,
    );

    if (result != null && result['status'] == 'success') {
      if (mounted) {
        context.read<WorkoutProvider>().setWorkout(result['workout']);
      }
    }
    
    setState(() => _isLoading = false);
  }

  @override
  Widget build(BuildContext context) {
    // ========================================================================
    // Provider State Access
    // ========================================================================
    // Using context.watch() to listen for changes to the workout data.
    // When WorkoutProvider.setWorkout() is called anywhere in the app,
    // this widget will automatically rebuild with the new data.
    final workoutProvider = context.watch<WorkoutProvider>();
    final data = workoutProvider.currentWorkout;

    // ========================================================================
    // Empty State - No workout generated yet
    // ========================================================================
    // Shows a prompt with a generate button if there's no workout data
    if (data == null) {
      return Scaffold(
        appBar: AppBar(
          title: const Text("Start Workout"),
          centerTitle: true,
        ),
        body: Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.fitness_center, size: 64, color: Colors.grey),
              const SizedBox(height: 16),
              const Text(
                'No workout generated yet',
                style: TextStyle(fontSize: 18, fontWeight: FontWeight.w500),
              ),
              const SizedBox(height: 16),
              // Generate button with loading spinner
              ElevatedButton(
                onPressed: _isLoading ? null : _generateWorkout,
                child: _isLoading
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Text('Generate Workout'),
              ),
            ],
          ),
        ),
      );
    }

    // ========================================================================
    // Workout Display - Parse the generator response
    // ========================================================================
    // The response structure from the generator is:
    // {
    //   "workout": {
    //     "workout_type": "upper_body",
    //     "duration": 60,
    //     "exercises": [...],
    //     ...
    //   },
    //   "program_day": 1,
    //   "can_skip": true,
    //   "skip_preview": "lower_body"
    // }
    final workout = data['workout'] ?? {};
    final workoutType = workout['workout_type'] ?? 'Unknown';
    final duration = workout['duration'] ?? 0;
    final exercises = workout['exercises'] as List<dynamic>? ?? [];
    final muscleGroups = _getMuscleGroups(workoutType);

    return Scaffold(
      appBar: AppBar(
        title: const Text("Start Workout"),
        centerTitle: true,
      ),
      body: Padding(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Header
            const Text(
              "Today's Workout",
              style: TextStyle(
                fontSize: 28,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 16),
            
            // Workout overview card 
            Card(
              elevation: 4,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(16),
              ),
              child: Padding(
                padding: const EdgeInsets.all(16.0),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // Workout type
                    Text(
                      _formatWorkoutType(workoutType),
                      style: const TextStyle(
                        fontSize: 20,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        const Icon(Icons.timer, size: 18),
                        const SizedBox(width: 6),
                        Text("Estimated Time: $duration min"),
                      ],
                    ),
                    const SizedBox(height: 12),
                    const Text(
                      "Muscle Groups",
                      style: TextStyle(fontWeight: FontWeight.w500),
                    ),
                    const SizedBox(height: 8),
                    // Muscle group chips based on workout type
                    Wrap(
                      spacing: 8,
                      children: muscleGroups
                          .map((group) => Chip(label: Text(group)))
                          .toList(),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),
            
            // ================================================================
            // Exercise List - Raw JSON for now
            // ================================================================
            // Currently showing raw JSON for debugging/testing.
            // A teammate will build out the proper exercise card UI.
            // They can access exercises via: context.watch<WorkoutProvider>().exercises
            Expanded(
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
                      Expanded(
                        child: ListView.builder(
                          itemCount: exercises.length,
                          itemBuilder: (context, index) {
                            final exercise = exercises[index] as Map<String, dynamic>;
                            return Card(
                              margin: const EdgeInsets.only(bottom: 8),
                              child: Padding(
                                padding: const EdgeInsets.all(8),
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      'Exercise ${index + 1}',
                                      style: const TextStyle(fontWeight: FontWeight.bold),
                                    ),
                                    const SizedBox(height: 4),
                                    // Display each key-value pair
                                    ...exercise.entries.map((entry) => Text(
                                      '${entry.key}: ${entry.value}',
                                      style: const TextStyle(fontSize: 12),
                                    )),
                                  ],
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
            
            // Action buttons
            SizedBox(
              width: double.infinity,
              height: 56,
              child: ElevatedButton(
                onPressed: () {},
                style: ElevatedButton.styleFrom(
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(14),
                  ),
                ),
                child: const Text(
                  "Start Workout",
                  style: TextStyle(fontSize: 18),
                ),
              ),
            ),
            const SizedBox(height: 12),
            // Row with Skip and View Exercises buttons
            Row(
              children: [
                // Skip button
                Expanded(
                  child: SizedBox(
                    height: 48,
                    child: OutlinedButton(
                      onPressed: _isLoading ? null : _skipWorkout,
                      style: OutlinedButton.styleFrom(
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(14),
                        ),
                      ),
                      child: _isLoading
                          ? const SizedBox(
                              width: 16,
                              height: 16,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Text("Skip"),
                    ),
                  ),
                ),
                const SizedBox(width: 12),
                // View Exercises button
                Expanded(
                  child: SizedBox(
                    height: 48,
                    child: OutlinedButton(
                      onPressed: () {},
                      style: OutlinedButton.styleFrom(
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(14),
                        ),
                      ),
                      child: const Text("View Exercises"),
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  // Converts workout_type from snake_case to Title Case for display
  String _formatWorkoutType(String type) {
    return type
        .split('_')
        .map((word) => word[0].toUpperCase() + word.substring(1))
        .join(' ');
  }

  // Returns muscle groups based on workout type
  // This is hardcoded for now but matches what the generator targets
  List<String> _getMuscleGroups(String workoutType) {
    switch (workoutType.toLowerCase()) {
      case 'push':
        return ['Chest', 'Shoulders', 'Triceps'];
      case 'pull':
        return ['Back', 'Biceps', 'Rear Delts'];
      case 'legs':
        return ['Quads', 'Hamstrings', 'Glutes', 'Calves'];
      case 'upper_body':
        return ['Chest', 'Back', 'Shoulders', 'Arms'];
      case 'full_body':
        return ['Full Body'];
      case 'cardio':
        return ['Cardio'];
      default:
        return ['General'];
    }
  }
}