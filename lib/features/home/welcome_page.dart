import 'package:flutter/material.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:provider/provider.dart';
import 'package:personal_trainer_app/features/shared/widgets/color_card.dart';
import 'package:personal_trainer_app/features/shared/services/workout_api.dart';
import 'package:personal_trainer_app/features/shared/services/workout_provider.dart';
import '../home/home_shell.dart';

class WelcomePage extends StatefulWidget {
  const WelcomePage({super.key});

  @override
  State<WelcomePage> createState() => _WelcomePageState();
}

class _WelcomePageState extends State<WelcomePage> {
  bool _isLoading = false;
  String? _errorMessage;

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
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    final result = await WorkoutApiService.generateWorkout(testUserData);

    setState(() {
      _isLoading = false;
    });

    if (result != null && result['status'] == 'success') {
      // Save to Provider instead of static class
      if (mounted) {
        context.read<WorkoutProvider>().setWorkout(result['workout']);
      }
      
      // Switch to workout tab using global key
      homeShellKey.currentState?.switchToWorkoutTab();
    } else {
      setState(() {
        _errorMessage = 'Failed to generate workout. Is the backend running?';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final userEmail = FirebaseAuth.instance.currentUser?.email ?? 'User';

    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            'Welcome, $userEmail!',
            style: Theme.of(context).textTheme.headlineMedium,
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 20),
          const ColorCard(text: 'Dashboard'),
          const SizedBox(height: 12),
          Text('Test User: ${testUserData["name"]}'),
          Text('Goal: ${testUserData["goal"]}'),  
          Text('Duration: ${testUserData["workout_duration_minutes"]} min'),
          const SizedBox(height: 12),
          if (_errorMessage != null)
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: Text(
                _errorMessage!,
                style: const TextStyle(color: Colors.red),
              ),
            ),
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
    );
  }
}