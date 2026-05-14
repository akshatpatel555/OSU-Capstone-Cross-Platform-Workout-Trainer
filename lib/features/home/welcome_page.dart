// lib/features/home/welcome_page.dart

import 'package:flutter/material.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:provider/provider.dart';
import 'package:personal_trainer_app/features/shared/widgets/color_card.dart';
import 'package:personal_trainer_app/features/workout/services/workout_api.dart';
import 'package:personal_trainer_app/features/workout/services/workout_provider.dart';
import 'package:personal_trainer_app/features/shared/services/current_user_provider.dart';
import 'package:personal_trainer_app/features/shared/widgets/color_card.dart';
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

  bool _loadingDashboardStats = true;
  Map<String, dynamic>? _dashboardStats;

  @override
  void initState() {
    super.initState();
    _loadSurveyData();
    _loadDashboardStats();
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

  Future<void> _loadDashboardStats() async {
  try {
    final mongoUserId = context.read<CurrentUserProvider>().mongoUserId;
    if (mongoUserId == null || mongoUserId.isEmpty) {
      setState(() {
        _loadingDashboardStats = false;
        _dashboardStats = null;
      });
      return;
    }
    final result = await WorkoutApiService.getDashboardStats(
      userId: mongoUserId,
    );
    if (!mounted) return;
    setState(() {
      _dashboardStats = result;
      _loadingDashboardStats = false;
    });
  } catch (e) {
    debugPrint('Failed to load dashboard stats: $e');
    if (!mounted) return;
    setState(() {
      _dashboardStats = null;
      _loadingDashboardStats = false;
    });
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
    return {"user_id": mongoUserId};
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
        _errorMessage =
            "Missing Mongo user id. Please log out and log back in.";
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
    final workoutsCompleted = _dashboardStats?['workouts_completed']?.toString() ?? '--';
    final totalMinutesWorkedOut = _dashboardStats?['total_minutes_worked_out']?.toString() ?? '--';
    final currentStreak = _dashboardStats?['current_streak']?.toString() ?? '--';

    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // --- Welcome Header ---
          Text(
            'Welcome back,',
            style: Theme.of(context).textTheme.titleMedium?.copyWith(
                  color: Colors.grey[600],
                ),
          ),
          Text(
            displayName,
            style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                  fontWeight: FontWeight.bold,
                ),
          ),
          const SizedBox(height: 24),

          // --- Quick Stats Row ---
          Row(
            children: [
              Expanded(
                child: _StatCard(
                  icon: Icons.fitness_center,
                  label: 'Goal',
                  value: goal,
                  color: Colors.blue,
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: _StatCard(
                  icon: Icons.speed,
                  label: 'Level',
                  value: experienceLevel,
                  color: Colors.green,
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: _StatCard(
                  icon: Icons.calendar_today,
                  label: 'Days/Week',
                  value: '$workoutDaysPerWeek',
                  color: Colors.orange,
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: _StatCard(
                  icon: Icons.timer,
                  label: 'Duration',
                  value: '$workoutDurationMinutes min',
                  color: Colors.purple,
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: _StatCard(
                  icon: includeCardio ? Icons.favorite : Icons.favorite_border,
                  label: 'Cardio',
                  value: includeCardio ? 'Yes' : 'No',
                  color: Colors.red,
                ),
              ),
              const SizedBox(width: 12),
              const Expanded(child: SizedBox()), // Empty slot for balance
            ],
          ),
          const SizedBox(height: 32),

          // --- Generate Workout Button ---
          if (_errorMessage != null)
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: Text(
                _errorMessage!,
                style: const TextStyle(color: Colors.red),
              ),
            ),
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
                _isLoading ? 'Generating...' : 'Generate Next Workout',
                style: const TextStyle(fontSize: 16),
              ),
              style: ElevatedButton.styleFrom(
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
              ),
            ),
          ),
          const SizedBox(height: 32),

          // --- Recent Activity Section (Placeholder) ---
          Text(
            'Recent Activity',
            style: Theme.of(context).textTheme.titleLarge?.copyWith(
                  fontWeight: FontWeight.bold,
                ),
          ),
          const SizedBox(height: 12),
          StreamBuilder<QuerySnapshot>(
            stream: FirebaseAuth.instance.currentUser == null
                ? null
                : FirebaseFirestore.instance
                    .collection('users')
                    .doc(FirebaseAuth.instance.currentUser!.uid)
                    .collection('completed_workouts')
                    .orderBy('completed_at', descending: true)
                    .limit(5)
                    .snapshots(),
            builder: (context, snapshot) {
              if (snapshot.connectionState == ConnectionState.waiting) {
                return const Center(child: CircularProgressIndicator());
              }
              if (!snapshot.hasData || snapshot.data!.docs.isEmpty) {
                return Card(
                  elevation: 0,
                  color: Colors.grey[100],
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Row(
                      children: [
                        Icon(Icons.history, color: Colors.grey[400], size: 32),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'No workouts yet',
                                style: TextStyle(
                                  fontWeight: FontWeight.w600,
                                  color: Colors.grey[700],
                                ),
                              ),
                              Text(
                                'Complete a workout to see it here',
                                style: TextStyle(
                                  color: Colors.grey[500],
                                  fontSize: 12,
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                );
              }
              final workouts = snapshot.data!.docs;
              return Column(
                children: [
                  for (final doc in workouts)
                    Card(
                      elevation: 0,
                      color: Colors.grey[100],
                      child: ListTile(
                        leading: const Icon(Icons.check_circle, color: Colors.green),
                        title: Text(
                          doc['workout_type'] ?? 'Workout',
                          style: const TextStyle(fontWeight: FontWeight.bold),
                        ),
                        subtitle: Text(
                          'Completed on ' +
                              (doc['completed_at'] != null
                                  ? DateTime.tryParse(doc['completed_at']) != null
                                      ? '${DateTime.parse(doc['completed_at']).toLocal().toString().split(' ')[0]}'
                                      : doc['completed_at'].toString()
                                  : 'Unknown'),
                        ),
                        trailing: Text(
                          (doc['duration'] != null ? '${doc['duration']} min' : ''),
                          style: const TextStyle(color: Colors.grey),
                        ),
                      ),
                    ),
                ],
              );
            },
          ),
          const SizedBox(height: 24),

          // Statistics section removed
        ],
      ),
    );
  }
}

/// Quick stat card widget
class _StatCard extends StatelessWidget {
  final IconData icon;
  final String label;
  final String value;
  final Color color;

  const _StatCard({
    required this.icon,
    required this.label,
    required this.value,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    return Card(
      elevation: 0,
      color: color.withOpacity(0.1),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, color: color, size: 24),
            const SizedBox(height: 8),
            Text(
              label,
              style: TextStyle(
                color: Colors.grey[600],
                fontSize: 12,
              ),
            ),
            const SizedBox(height: 4),
            Text(
              value,
              style: const TextStyle(
                fontWeight: FontWeight.bold,
                fontSize: 16,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Placeholder stat widget for future data
class _PlaceholderStat extends StatelessWidget {
  final String label;
  final String value;

  const _PlaceholderStat({
    required this.label,
    required this.value,
  });

  @override
  Widget build(BuildContext context) {
    return Card(
      elevation: 0,
      color: Colors.grey[100],
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              label,
              style: TextStyle(
                color: Colors.grey[600],
                fontSize: 12,
              ),
            ),
            const SizedBox(height: 4),
            Text(
              value,
              style: TextStyle(
                fontWeight: FontWeight.bold,
                fontSize: 20,
                color: Colors.grey[400],
              ),
            ),
          ],
        ),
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