import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:personal_trainer_app/features/shared/services/workout_api.dart';
import 'package:personal_trainer_app/features/shared/services/workout_provider.dart';
import 'package:personal_trainer_app/features/shared/widgets/exercise_card.dart';

class WorkoutPage extends StatefulWidget {
  const WorkoutPage({super.key});

  @override
  State<WorkoutPage> createState() => _WorkoutPageState();
}

class _WorkoutPageState extends State<WorkoutPage> {
  bool _isWorkoutActive = false;
  bool _isLoading = false;
  late final PageController _pageController;
  int _currentPageIndex = 0;

  final Map<String, dynamic> testUserData = {
    "user_id": "697a88311c0134d52db51bfa",
  };

  @override
  void initState() {
    super.initState();
    _pageController = PageController(initialPage: 0);
  }

  @override
  void dispose() {
    _pageController.dispose();
    super.dispose();
  }

  Future<void> _generateWorkout() async {
    setState(() => _isLoading = true);

    final result = await WorkoutApiService.generateWorkout(testUserData);

    if (!mounted) return;

    if (result != null && result['status'] == 'success') {
      context.read<WorkoutProvider>().setWorkout(result['workout']);
    }

    setState(() => _isLoading = false);
  }

  Future<void> _skipWorkout() async {
    setState(() => _isLoading = true);

    final workoutProvider = context.read<WorkoutProvider>();
    final currentData = workoutProvider.currentWorkout;
    final currentDay = currentData?['program_day'] ?? 1;

    final result = await WorkoutApiService.skipWorkout(
      testUserData['user_id'],
      currentDay,
    );

    if (!mounted) return;

    if (result != null && result['status'] == 'success') {
      context.read<WorkoutProvider>().setWorkout(result['workout']);
    }

    setState(() => _isLoading = false);
  }

  void _startWorkout() {
    setState(() {
      _isWorkoutActive = true;
      _currentPageIndex = 0;
    });
    if (_pageController.hasClients) {
      _pageController.jumpToPage(0);
    }
  }

  void _finishWorkout() {
    setState(() {
      _isWorkoutActive = false;
      _currentPageIndex = 0;
    });
  }

  @override
  Widget build(BuildContext context) {
    final workoutProvider = context.watch<WorkoutProvider>();
    final data = workoutProvider.currentWorkout;

    if (data == null) {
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

    final workout = (data['workout'] as Map?)?.cast<String, dynamic>() ?? {};
    final exercises = (workout['exercises'] as List?)?.cast<dynamic>() ?? [];

    return Scaffold(
      appBar: AppBar(
        title: Text(
          _isWorkoutActive
              ? "Exercise ${_currentPageIndex + 1} of ${exercises.length}"
              : "Workout Ready",
        ),
        backgroundColor: const Color.fromARGB(255, 52, 151, 61),
        foregroundColor: Colors.white,
      ),
      body: _isWorkoutActive
          ? _buildPagedTrackingView(exercises)
          : _buildStartView(workout),
    );
  }

  Widget _buildStartView(Map<String, dynamic> workout) {
    final exercises = (workout['exercises'] as List?)?.cast<dynamic>() ?? [];

    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          const Icon(Icons.fitness_center, size: 100, color: Colors.blueAccent),
          const SizedBox(height: 20),
          Text(
            workout['workout_type']?.toString().toUpperCase() ?? "WORKOUT",
            style: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
          ),
          Text(
            "${workout['duration']} min | ${exercises.length} Exercises",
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
                          final exercise =
<<<<<<< HEAD
                              exercises[index] as Map<String, dynamic>;
=======
                              (exercises[index] as Map).cast<String, dynamic>();

>>>>>>> 53121d3 (fix: remove stale TODO, fix exercise map cast)
                          final name =
                              exercise['name']?.toString() ?? 'Unknown';
                          final thumb = (exercise['thumbnail_url'] ??
                                  exercise['thumbnailUrl'] ??
                                  exercise['thumbnail'] ??
                                  '')
                              .toString()
                              .trim();

                          return ExerciseCard(
                            title: "${index + 1}. $name",
                            thumbnailUrl: thumb.isEmpty ? null : thumb,
                            onTap: () => debugPrint('Tapped exercise: $name'),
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
                onPressed: _isLoading ? null : _generateWorkout,
                child: const Text("Regenerate"),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildPagedTrackingView(List<dynamic> exercises) {
    return Column(
      children: [
        LinearProgressIndicator(
          value: exercises.isEmpty
              ? 0
              : (_currentPageIndex + 1) / exercises.length,
          backgroundColor: Colors.grey[300],
          color: Colors.blueAccent,
          minHeight: 8,
        ),
        Expanded(
          child: PageView.builder(
            controller: _pageController,
            physics: const NeverScrollableScrollPhysics(),
            onPageChanged: (index) => setState(() => _currentPageIndex = index),
            itemCount: exercises.length,
            itemBuilder: (context, index) =>
                _buildExercisePage(exercises, index),
          ),
        ),
        _buildNavigationButtons(exercises),
      ],
    );
  }

  Widget _buildExercisePage(List<dynamic> exercises, int index) {
    final exercise = (exercises[index] as Map).cast<String, dynamic>();

    return Padding(
      padding: const EdgeInsets.all(24.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            exercise['category']?.toString().toUpperCase() ?? "EXERCISE",
            style: const TextStyle(
              color: Colors.blueAccent,
              fontWeight: FontWeight.bold,
              letterSpacing: 1.5,
            ),
          ),
          Text(
            exercise['name']?.toString() ?? "Unknown",
            style: const TextStyle(fontSize: 32, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 30),
          _buildSetHeader(),
          Expanded(
            child: ListView(
              children: [
                ...List.generate(3, (setIndex) => _buildSetRow(setIndex + 1)),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildNavigationButtons(List<dynamic> exercises) {
    final bool isLastPage = _currentPageIndex == exercises.length - 1;

    return Container(
      padding: const EdgeInsets.all(20),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(
            children: [
              if (_currentPageIndex > 0)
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
                      _finishWorkout();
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
            child: Text(
              "SET",
              style: TextStyle(fontWeight: FontWeight.bold, color: Colors.grey),
            ),
          ),
          Expanded(
            flex: 2,
            child: Text(
              "WEIGHT",
              textAlign: TextAlign.center,
              style: TextStyle(fontWeight: FontWeight.bold, color: Colors.grey),
            ),
          ),
          Expanded(
            flex: 2,
            child: Text(
              "REPS",
              textAlign: TextAlign.center,
              style: TextStyle(fontWeight: FontWeight.bold, color: Colors.grey),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSetRow(int setNum) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8.0),
      child: Row(
        children: [
          Expanded(
            flex: 1,
            child: CircleAvatar(
              radius: 15,
              backgroundColor: Colors.blueAccent.withOpacity(0.1),
              child: Text(
                "$setNum",
                style: const TextStyle(fontSize: 12),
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