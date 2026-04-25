// lib/features/home/welcome_page.dart

import 'package:flutter/material.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:provider/provider.dart';
import 'package:personal_trainer_app/features/shared/widgets/color_card.dart';
import 'package:personal_trainer_app/features/workout/services/workout_api.dart';
import 'package:personal_trainer_app/features/workout/services/workout_provider.dart';
import 'package:personal_trainer_app/features/shared/services/current_user_provider.dart';
import '../home/home_shell.dart';

class WelcomePage extends StatefulWidget {
  const WelcomePage({super.key});

  @override
  State<WelcomePage> createState() => _WelcomePageState();
}

class _WelcomePageState extends State<WelcomePage> {
  bool _isLoading = false;
  String? _errorMessage;

  // final Map<String, dynamic> testUserData = {
  //   "user_id": "697a88311c0134d52db51bfa",
  // };


  Map<String, dynamic>? _surveyData;
  bool _loadingSurveyData = true;

  @override
  void initState() {
    super.initState();
    _loadSurveyData();
  }

  Future<void> _loadSurveyData() async {
    try {
      final user = FirebaseAuth.instance.currentUser;
      if (user == null) {
        setState(() => _loadingSurveyData = false);
        return;
      }

      final doc = await FirebaseFirestore.instance
          .collection('users')
          .doc(user.uid)
          .get();

      if (doc.exists) {
        setState(() {
          _surveyData = doc.data();
          _loadingSurveyData = false;
        });
      } else {
        setState(() => _loadingSurveyData = false);
      }
    } catch (e) {
      debugPrint('Failed to load survey data: $e');
      setState(() => _loadingSurveyData = false);
    }
  }

  // Map<String, dynamic> _buildUserData() {
  //   final String userId = testUserData["user_id"];
  //   return {
  //     "user_id": userId,
  //   };
  // }
  Map<String, dynamic> _buildUserData() {
    final mongoUserId = context.read<CurrentUserProvider>().mongoUserId;
    return {
      "user_id": mongoUserId,
    };
  }

  Future<void> _generateWorkout() async {
    final provider = context.read<WorkoutProvider>();

    // If a workout already exists, just navigate to it.
    if (provider.hasWorkout) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        homeShellKey.currentState?.switchToWorkoutTab();
      });
      return;
    }

    // Otherwise generate one first.
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    final mongoUserId = context.read<CurrentUserProvider>().mongoUserId;
    if (mongoUserId == null || mongoUserId.isEmpty) {
      setState(() {
        _isLoading = false;
        _errorMessage = "Missing Mongo user id. Please log out and log back in.";
      });
      return;
    }

    final result = await WorkoutApiService.generateWorkout(_buildUserData());
    setState(() => _isLoading = false);

    if (result != null && result['status'] == 'success') {
      if (!mounted) return;
      context.read<WorkoutProvider>().setWorkout(result['workout']);
      WidgetsBinding.instance.addPostFrameCallback((_) {
        homeShellKey.currentState?.switchToWorkoutTab();
      });
    } else {
      setState(() {
        _errorMessage = 'Failed to generate workout. Is the backend running?';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final userEmail = FirebaseAuth.instance.currentUser?.email ?? 'User';

    if (_loadingSurveyData) {
      return const Center(child: CircularProgressIndicator());
    }

    if (_surveyData == null) {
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
            const Text('Please complete the survey to get started.'),
          ],
        ),
      );
    }

    final name = (_surveyData?['name'] as String?)?.trim();
    final displayName = (name != null && name.isNotEmpty) ? name : userEmail;

    final experienceLevel = _surveyData?['experienceLevel'] ?? 'Beginner';
    final goal = _surveyData?['goal'] ?? 'General Fitness';
    final workoutDurationMinutes = _surveyData?['workoutDurationMinutes'] ?? 60;
    final includeCardio = _surveyData?['includeCardio'] ?? false;
    final workoutDaysPerWeek = _surveyData?['workoutDaysPerWeek'] ?? 3;
    final hasWorkout = context.watch<WorkoutProvider>().hasWorkout;

    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            'Welcome, $displayName!',
            style: Theme.of(context).textTheme.headlineMedium,
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 20),
          const ColorCard(text: 'Dashboard'),
          const SizedBox(height: 20),

          Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Name: $displayName'),
              Text('Experience: $experienceLevel'),
              Text('Goal: $goal'),
              Text('Workout duration: $workoutDurationMinutes minutes'),
              Text('Cardio: ${includeCardio ? 'Yes' : 'No'}'),
              Text('Days per week: $workoutDaysPerWeek'),
            ],
          ),

          const SizedBox(height: 16),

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
                : Text('Next Workout'),
          ),

          const SizedBox(height: 20),
        ],
      ),
    );
  }
}


// import 'package:flutter/material.dart';
// import 'package:firebase_auth/firebase_auth.dart';
// import 'package:cloud_firestore/cloud_firestore.dart';
// import 'package:provider/provider.dart';
// import 'package:personal_trainer_app/features/shared/widgets/color_card.dart';
// import 'package:personal_trainer_app/features/shared/services/workout_api.dart';
// import 'package:personal_trainer_app/features/shared/services/workout_provider.dart';
// import '../home/home_shell.dart';

// class WelcomePage extends StatefulWidget {
//   const WelcomePage({super.key});

//   @override
//   State<WelcomePage> createState() => _WelcomePageState();
// }

// class _WelcomePageState extends State<WelcomePage> {
//   bool _isLoading = false;
//   String? _errorMessage;

//   final Map<String, dynamic> testUserData = {
//     "user_id": "697a88311c0134d52db51bfa",
//   };
//   // User survey data loaded from Firestore
//   Map<String, dynamic>? _surveyData;
//   bool _loadingSurveyData = true;

//   @override
//   void initState() {
//     super.initState();
//     _loadSurveyData();
//   }

//   /// Load the user's survey answers from Firestore
//   Future<void> _loadSurveyData() async {
//     try {
//       final user = FirebaseAuth.instance.currentUser;
//       if (user == null) {
//         setState(() => _loadingSurveyData = false);
//         return;
//       }

//       final doc = await FirebaseFirestore.instance
//           .collection('users')
//           .doc(user.uid)
//           .get();

//       if (doc.exists) {
//         setState(() {
//           _surveyData = doc.data();
//           _loadingSurveyData = false;
//         });
//       } else {
//         setState(() => _loadingSurveyData = false);
//       }
//     } catch (e) {
//       debugPrint('Failed to load survey data: $e');
//       setState(() => _loadingSurveyData = false);
//     }
//   }

//     Map<String, dynamic> _buildUserData() {
//       final String userId = testUserData["user_id"];
//       return {
//         "user_id": userId,
//       };
//     }


//   Future<void> _generateWorkout() async {
//     setState(() {
//       _isLoading = true;
//       _errorMessage = null;
//     });

//     final userData = _buildUserData();
//     final result = await WorkoutApiService.generateWorkout(userData);

//     setState(() {
//       _isLoading = false;
//     });

//     if (result != null && result['status'] == 'success') {
//       if (!mounted) return;

//       context.read<WorkoutProvider>().setWorkout(result['workout']);

//       WidgetsBinding.instance.addPostFrameCallback((_) {
//         homeShellKey.currentState?.switchToWorkoutTab();
//       });
//     } else {
//       setState(() {
//         _errorMessage = 'Failed to generate workout. Is the backend running?';
//       });
//     }
//   }

//   @override
//   Widget build(BuildContext context) {
//     final userEmail = FirebaseAuth.instance.currentUser?.email ?? 'User';

//     // Show loading indicator while fetching survey data
//     if (_loadingSurveyData) {
//       return const Center(child: CircularProgressIndicator());
//     }

//     // If no survey data found, show placeholder
//     if (_surveyData == null) {
//       return Center(
//         child: Column(
//           mainAxisSize: MainAxisSize.min,
//           children: [
//             Text(
//               'Welcome, $userEmail!',
//               style: Theme.of(context).textTheme.headlineMedium,
//               textAlign: TextAlign.center,
//             ),
//             const SizedBox(height: 20),
//             const Text('Please complete the survey to get started.'),
//           ],
//         ),
//       );
//     }

//     // Extract survey answers
//     final name = _surveyData?['name'] ?? userEmail;
//     final experienceLevel = _surveyData?['experienceLevel'] ?? 'Beginner';
//     final goal = _surveyData?['goal'] ?? 'General Fitness';
//     final workoutDurationMinutes = _surveyData?['workoutDurationMinutes'] ?? 60;
//     final includeCardio = _surveyData?['includeCardio'] ?? false;
//     final workoutDaysPerWeek = _surveyData?['workoutDaysPerWeek'] ?? 3;


//     return Center(
//       child: Column(
//         mainAxisSize: MainAxisSize.min,
//         children: [
//           Text(
//             'Welcome, $userEmail!',
//             style: Theme.of(context).textTheme.headlineMedium,
//             textAlign: TextAlign.center,
//           ),
//           const SizedBox(height: 20),
//           const ColorCard(text: 'Dashboard'),
//           const SizedBox(height: 20),

//           // --- Display user's survey answers ---
//           Column(
//             mainAxisSize: MainAxisSize.min,
//             crossAxisAlignment: CrossAxisAlignment.start,
//             children: [
//               Text('Name: $name'),
//               Text('Experience: $experienceLevel'),
//               Text('Goal: $goal'),
//               Text('Workout duration: $workoutDurationMinutes minutes'),
//               Text('Cardio: ${includeCardio ? 'Yes' : 'No'}'),
//               Text('Days per week: $workoutDaysPerWeek'),
//             ],
//           ),

//           const SizedBox(height: 16),

//           if (_errorMessage != null)
//             Padding(
//               padding: const EdgeInsets.only(bottom: 12),
//               child: Text(
//                 _errorMessage!,
//                 style: const TextStyle(color: Colors.red),
//               ),
//             ),

//           ElevatedButton(
//             onPressed: _isLoading ? null : _generateWorkout,
//             child: _isLoading
//                 ? const SizedBox(
//                     width: 16,
//                     height: 16,
//                     child: CircularProgressIndicator(strokeWidth: 2),
//                   )
//                 : const Text('Generate Workout'),
//           ),

//           const SizedBox(height: 20),
//         ],
//       ),
//     );

//   }
// }