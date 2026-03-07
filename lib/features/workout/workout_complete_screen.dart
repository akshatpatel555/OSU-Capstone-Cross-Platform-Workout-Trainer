// lib/features/workout/workout_complete_screen.dart
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:personal_trainer_app/features/workout/services/workout_provider.dart';

class WorkoutCompleteScreen extends StatefulWidget {
  const WorkoutCompleteScreen({super.key});

  @override
  State<WorkoutCompleteScreen> createState() => _WorkoutCompleteScreenState();
}

class _WorkoutCompleteScreenState extends State<WorkoutCompleteScreen>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;
  late final Animation<double> _fadeIn;
  late final Animation<double> _scaleIn;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      duration: const Duration(milliseconds: 800),
      vsync: this,
    );
    _fadeIn = CurvedAnimation(parent: _controller, curve: Curves.easeOut);
    _scaleIn = Tween<double>(begin: 0.7, end: 1.0).animate(
      CurvedAnimation(parent: _controller, curve: Curves.elasticOut),
    );
    _controller.forward();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final provider = context.read<WorkoutProvider>();
    final active = provider.activeWorkout;

    // ── Compute stats ────────────────────────────────────────────────────────
    final workoutType =
        active?.workoutMeta['workout_type']?.toString().replaceAll('_', ' ') ??
            'Workout';
    final duration =
        active?.workoutMeta['duration']?.toString() ?? '—';
    final totalExercises = active?.totalExercises ?? 0;
    final completedExercises = active?.completedExerciseCount ?? 0;
    final totalSets = active?.exercises
            .fold<int>(0, (sum, ex) => sum + ex.sets.length) ??
        0;
    final loggedSets = active?.exercises.fold<int>(
            0,
            (sum, ex) =>
                sum + ex.sets.where((s) => s.isCompleted).length) ??
        0;

    final motivationalMessages = [
      "You showed up and crushed it. That's what it takes.",
      "Every rep counts. Great work today!",
      "Consistency beats perfection. Keep going!",
      "That's another workout in the books. You're getting stronger!",
      "Hard work pays off. See you next session!",
    ];
    final message = motivationalMessages[
        DateTime.now().millisecond % motivationalMessages.length];

    return Scaffold(
      backgroundColor: const Color(0xFFF5F7F5),
      body: SafeArea(
        child: FadeTransition(
          opacity: _fadeIn,
          child: SingleChildScrollView(
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 32),
              child: Column(
                children: [
                  // ── Trophy icon ────────────────────────────────────────────
                  ScaleTransition(
                    scale: _scaleIn,
                    child: Container(
                      width: 120,
                      height: 120,
                      decoration: BoxDecoration(
                        color: const Color.fromARGB(255, 52, 151, 61),
                        shape: BoxShape.circle,
                        boxShadow: [
                          BoxShadow(
                            color: const Color.fromARGB(255, 52, 151, 61)
                                .withOpacity(0.35),
                            blurRadius: 30,
                            offset: const Offset(0, 10),
                          ),
                        ],
                      ),
                      child: const Icon(
                        Icons.emoji_events_rounded,
                        size: 60,
                        color: Colors.white,
                      ),
                    ),
                  ),
                  const SizedBox(height: 24),

                  // ── Headline ───────────────────────────────────────────────
                  const Text(
                    'Workout Complete!',
                    style: TextStyle(
                      fontSize: 30,
                      fontWeight: FontWeight.bold,
                      color: Color(0xFF1A1A1A),
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    workoutType.toUpperCase(),
                    style: const TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w600,
                      color: Color.fromARGB(255, 52, 151, 61),
                      letterSpacing: 2,
                    ),
                  ),
                  const SizedBox(height: 32),

                  // ── Stats card ─────────────────────────────────────────────
                  Container(
                    width: double.infinity,
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(20),
                      boxShadow: [
                        BoxShadow(
                          color: Colors.black.withOpacity(0.06),
                          blurRadius: 16,
                          offset: const Offset(0, 4),
                        ),
                      ],
                    ),
                    padding: const EdgeInsets.symmetric(
                        vertical: 24, horizontal: 20),
                    child: Column(
                      children: [
                        const Text(
                          'Your Stats',
                          style: TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.bold,
                            color: Color(0xFF1A1A1A),
                          ),
                        ),
                        const SizedBox(height: 20),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceAround,
                          children: [
                            _statTile(
                              Icons.timer_outlined,
                              '$duration min',
                              'Duration',
                            ),
                            _verticalDivider(),
                            _statTile(
                              Icons.fitness_center,
                              '$completedExercises / $totalExercises',
                              'Exercises',
                            ),
                            _verticalDivider(),
                            _statTile(
                              Icons.check_circle_outline,
                              '$loggedSets / $totalSets',
                              'Sets Logged',
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 24),

                  // ── Motivational message ───────────────────────────────────
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(20),
                    decoration: BoxDecoration(
                      color: const Color.fromARGB(255, 52, 151, 61)
                          .withOpacity(0.08),
                      borderRadius: BorderRadius.circular(16),
                      border: Border.all(
                        color: const Color.fromARGB(255, 52, 151, 61)
                            .withOpacity(0.2),
                      ),
                    ),
                    child: Row(
                      children: [
                        const Text('🏅', style: TextStyle(fontSize: 28)),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Text(
                            message,
                            style: const TextStyle(
                              fontSize: 15,
                              color: Color(0xFF1A1A1A),
                              height: 1.5,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 40),

                  // ── Buttons ────────────────────────────────────────────────
                  ElevatedButton(
                    onPressed: () {
                      provider.clearWorkout();
                      // Pop back to workout tab
                      Navigator.of(context).popUntil((route) => route.isFirst);
                    },
                    style: ElevatedButton.styleFrom(
                      backgroundColor:
                          const Color.fromARGB(255, 52, 151, 61),
                      foregroundColor: Colors.white,
                      minimumSize: const Size(double.infinity, 54),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(14),
                      ),
                      elevation: 0,
                    ),
                    child: const Text(
                      'Generate Next Workout',
                      style: TextStyle(
                          fontSize: 16, fontWeight: FontWeight.w600),
                    ),
                  ),
                  const SizedBox(height: 12),
                  OutlinedButton(
                    onPressed: () {
                      // Navigate to home without clearing workout
                      Navigator.of(context).popUntil((route) => route.isFirst);
                    },
                    style: OutlinedButton.styleFrom(
                      foregroundColor:
                          const Color.fromARGB(255, 52, 151, 61),
                      minimumSize: const Size(double.infinity, 54),
                      side: const BorderSide(
                        color: Color.fromARGB(255, 52, 151, 61),
                      ),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(14),
                      ),
                    ),
                    child: const Text(
                      'Go to Home',
                      style: TextStyle(
                          fontSize: 16, fontWeight: FontWeight.w600),
                    ),
                  ),
                  const SizedBox(height: 24),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _statTile(IconData icon, String value, String label) {
    return Column(
      children: [
        Icon(icon, color: const Color.fromARGB(255, 52, 151, 61), size: 26),
        const SizedBox(height: 8),
        Text(
          value,
          style: const TextStyle(
            fontSize: 18,
            fontWeight: FontWeight.bold,
            color: Color(0xFF1A1A1A),
          ),
        ),
        const SizedBox(height: 4),
        Text(
          label,
          style: TextStyle(fontSize: 12, color: Colors.grey[500]),
        ),
      ],
    );
  }

  Widget _verticalDivider() {
    return Container(
      height: 60,
      width: 1,
      color: Colors.grey[200],
    );
  }
}