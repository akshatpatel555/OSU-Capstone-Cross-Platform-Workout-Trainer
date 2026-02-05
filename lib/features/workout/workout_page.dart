import 'package:flutter/material.dart';
import 'dart:convert';
import 'package:personal_trainer_app/features/shared/services/workout_api.dart';

class WorkoutState {
  static Map<String, dynamic>? currentWorkout;
}

class StartWorkoutScreen extends StatefulWidget {
  final Map<String, dynamic>? workoutData;

  const StartWorkoutScreen({
    super.key,
    this.workoutData,
  });

  @override
  State<StartWorkoutScreen> createState() => _StartWorkoutScreenState();
}

class _StartWorkoutScreenState extends State<StartWorkoutScreen> {
  bool _isLoading = false;

  final Map<String, dynamic> testUserData = {
    "user_id": "697a88311c0134d52db51bfa",
    "name": "Test User 1",
    "experience_level": "Beginner",
    "goal": "build muscle",
    "workout_location": "gym",
    "workout_duration_minutes": 60,
    "include_cardio": true,
    "workout_days_per_week": 4,
    "program_id": 1,
  };

  Future<void> _generateWorkout() async {
    setState(() => _isLoading = true);

    final result = await WorkoutApiService.generateWorkout(testUserData);

    if (result != null && result['status'] == 'success') {
      setState(() {
        WorkoutState.currentWorkout = result['workout'];
        _isLoading = false;
      });
    } else {
      setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final data = widget.workoutData ?? WorkoutState.currentWorkout;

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

    // Extract data from generator response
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
            const Text(
              "Today's Workout",
              style: TextStyle(
                fontSize: 28,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 16),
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
                        child: SingleChildScrollView(
                          child: SelectableText(
                            const JsonEncoder.withIndent('  ').convert(exercises),
                            style: const TextStyle(
                              fontFamily: 'monospace',
                              fontSize: 11,
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
            const SizedBox(height: 16),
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
            SizedBox(
              width: double.infinity,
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
          ],
        ),
      ),
    );
  }

  String _formatWorkoutType(String type) {
    return type
        .split('_')
        .map((word) => word[0].toUpperCase() + word.substring(1))
        .join(' ');
  }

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