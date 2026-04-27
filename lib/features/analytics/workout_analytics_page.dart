import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:personal_trainer_app/features/shared/services/current_user_provider.dart';
import 'package:personal_trainer_app/features/workout/services/workout_api.dart';

class WorkoutAnalyticsPage extends StatefulWidget {
  const WorkoutAnalyticsPage({
    super.key,
    required this.onGoHome,
  });

  final VoidCallback onGoHome;

  @override
  State<WorkoutAnalyticsPage> createState() => _WorkoutAnalyticsPageState();
}

class _WorkoutAnalyticsPageState extends State<WorkoutAnalyticsPage> {
  bool _isLoading = true;
  String? _error;
  Map<String, dynamic>? _analytics;

  @override
  void initState() {
    super.initState();
    _loadAnalytics();
  }

  Future<void> _loadAnalytics() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });

    final mongoUserId = context.read<CurrentUserProvider>().mongoUserId;

    if (mongoUserId == null || mongoUserId.isEmpty) {
      setState(() {
        _isLoading = false;
        _error = 'Missing Mongo user id. Please log out and log back in.';
      });
      return;
    }

    final result = await WorkoutApiService.getWorkoutAnalytics(
      userId: mongoUserId,
    );

    if (!mounted) return;

    if (result == null) {
      setState(() {
        _isLoading = false;
        _error = 'Could not load workout analytics. Is the backend running?';
      });
      return;
    }

    setState(() {
      _analytics = result;
      _isLoading = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    if (_isLoading) {
      return const Center(child: CircularProgressIndicator());
    }

    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.error_outline, size: 56, color: Colors.redAccent),
              const SizedBox(height: 16),
              Text(
                _error!,
                textAlign: TextAlign.center,
                style: const TextStyle(color: Colors.redAccent),
              ),
              const SizedBox(height: 16),
              ElevatedButton(
                onPressed: _loadAnalytics,
                child: const Text('Try Again'),
              ),
              const SizedBox(height: 8),
              TextButton.icon(
                onPressed: widget.onGoHome,
                icon: const Icon(Icons.home),
                label: const Text('Home'),
              ),
            ],
          ),
        ),
      );
    }

    final analytics = _analytics ?? {};
    final totalCompletedWorkouts =
        analytics['total_completed_workouts']?.toString() ?? '0';
    final totalWeightLifted =
        _formatNumber(analytics['total_weight_lifted']);

    final bodyGroups =
        (analytics['body_groups'] as Map?)?.cast<String, dynamic>() ?? {};

    return Scaffold(
      appBar: AppBar(
        title: const Text('Workout Analytics'),
        backgroundColor: const Color.fromARGB(255, 52, 151, 61),
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            tooltip: 'Refresh',
            onPressed: _loadAnalytics,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _loadAnalytics,
        child: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Row(
              children: [
                Expanded(
                  child: _SummaryCard(
                    icon: Icons.check_circle_outline,
                    label: 'Workouts Completed',
                    value: totalCompletedWorkouts,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: _SummaryCard(
                    icon: Icons.fitness_center,
                    label: 'Total Weight Lifted',
                    value: '$totalWeightLifted lbs',
                  ),
                ),
              ],
            ),
            const SizedBox(height: 24),

            const Text(
              'By Body Group',
              style: TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 12),

            _BodyGroupCard(
              title: 'Chest',
              icon: Icons.accessibility_new,
              data: bodyGroups['chest'],
            ),
            _BodyGroupCard(
              title: 'Back',
              icon: Icons.accessibility,
              data: bodyGroups['back'],
            ),
            _BodyGroupCard(
              title: 'Biceps',
              icon: Icons.sports_mma,
              data: bodyGroups['biceps'],
            ),
            _BodyGroupCard(
              title: 'Triceps',
              icon: Icons.sports_gymnastics,
              data: bodyGroups['triceps'],
            ),
            _BodyGroupCard(
              title: 'Legs',
              icon: Icons.directions_run,
              data: bodyGroups['legs'],
            ),
            _BodyGroupCard(
              title: 'Shoulders',
              icon: Icons.fitness_center,
              data: bodyGroups['shoulders'],
            ),

            const SizedBox(height: 24),

            ElevatedButton.icon(
              onPressed: widget.onGoHome,
              icon: const Icon(Icons.home),
              label: const Text('Home'),
              style: ElevatedButton.styleFrom(
                backgroundColor: const Color.fromARGB(255, 52, 151, 61),
                foregroundColor: Colors.white,
                minimumSize: const Size(double.infinity, 52),
              ),
            ),
          ],
        ),
      ),
    );
  }

  String _formatNumber(dynamic value) {
    if (value == null) return '0';

    final number = num.tryParse(value.toString());
    if (number == null) return '0';

    if (number % 1 == 0) {
      return number.toInt().toString();
    }

    return number.toStringAsFixed(2);
  }
}

class _SummaryCard extends StatelessWidget {
  const _SummaryCard({
    required this.icon,
    required this.label,
    required this.value,
  });

  final IconData icon;
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Card(
      elevation: 2,
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          children: [
            Icon(
              icon,
              color: const Color.fromARGB(255, 52, 151, 61),
              size: 32,
            ),
            const SizedBox(height: 12),
            Text(
              value,
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontSize: 22,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 6),
            Text(
              label,
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 13,
                color: Colors.grey[600],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _BodyGroupCard extends StatelessWidget {
  const _BodyGroupCard({
    required this.title,
    required this.icon,
    required this.data,
  });

  final String title;
  final IconData icon;
  final dynamic data;

  @override
  Widget build(BuildContext context) {
    final map = data is Map ? data.cast<String, dynamic>() : <String, dynamic>{};

    final totalWeight = _formatNumber(map['total_weight_lifted']);
    final completedSets = map['completed_sets']?.toString() ?? '0';

    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: ListTile(
        leading: CircleAvatar(
          backgroundColor:
              const Color.fromARGB(255, 52, 151, 61).withOpacity(0.12),
          child: Icon(
            icon,
            color: const Color.fromARGB(255, 52, 151, 61),
          ),
        ),
        title: Text(
          title,
          style: const TextStyle(fontWeight: FontWeight.bold),
        ),
        subtitle: Text('$completedSets completed sets'),
        trailing: Text(
          '$totalWeight lbs',
          style: const TextStyle(
            fontWeight: FontWeight.bold,
            fontSize: 15,
          ),
        ),
      ),
    );
  }

  String _formatNumber(dynamic value) {
    if (value == null) return '0';

    final number = num.tryParse(value.toString());
    if (number == null) return '0';

    if (number % 1 == 0) {
      return number.toInt().toString();
    }

    return number.toStringAsFixed(2);
  }
}