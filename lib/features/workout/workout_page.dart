import 'package:flutter/material.dart';

class WorkoutPage extends StatefulWidget {
  const WorkoutPage({super.key});

  @override
  State<WorkoutPage> createState() => _WorkoutPageState();
}

class _WorkoutPageState extends State<WorkoutPage> {
  bool _isWorkoutActive = false;
  late PageController _pageController;
  int _currentPageIndex = 0;

  // Hardcoded workout data based on your Python generator
  final List<Map<String, dynamic>> exercises = [
    {
      'name': 'Bench Press',
      'tier': 'Pillar',
      'sets': [
        {'weight': '', 'reps': ''},
        {'weight': '', 'reps': ''},
        {'weight': '', 'reps': ''},
      ]
    },
    {
      'name': 'Incline DB Fly',
      'tier': 'Accessory',
      'sets': [
        {'weight': '', 'reps': ''},
        {'weight': '', 'reps': ''},
        {'weight': '', 'reps': ''},
      ]
    },
    {
      'name': 'Tricep Pushdowns',
      'tier': 'Isolation',
      'sets': [
        {'weight': '', 'reps': ''},
        {'weight': '', 'reps': ''},
        {'weight': '', 'reps': ''},
      ]
    },
  ];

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

  void _startWorkout() {
    setState(() {
      _isWorkoutActive = true;
      _currentPageIndex = 0;
    });
    // Ensure the controller starts at page 0 if it was moved previously
    if (_pageController.hasClients) {
      _pageController.jumpToPage(0);
    }
  }

  void _finishWorkout() {
    setState(() {
      _isWorkoutActive = false;
      _currentPageIndex = 0;
    });
    // We jump back to 0 so the next time it opens, it's at the start
    if (_pageController.hasClients) {
      _pageController.jumpToPage(0);
    }
  }

  void _addSet(int exerciseIndex) {
    setState(() {
      exercises[exerciseIndex]['sets'].add({'weight': '', 'reps': ''});
    });
  }

  void _removeSet(int exerciseIndex) {
    setState(() {
      if (exercises[exerciseIndex]['sets'].length > 1) {
        exercises[exerciseIndex]['sets'].removeLast();
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(_isWorkoutActive 
            ? "Exercise ${_currentPageIndex + 1} of ${exercises.length}" 
            : "Workout Starter"),
        backgroundColor: const Color.fromARGB(255, 52, 151, 61),
        foregroundColor: Colors.white,
      ),
      body: _isWorkoutActive ? _buildPagedTrackingView() : _buildStartView(),
    );
  }

  Widget _buildStartView() {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          const Icon(Icons.fitness_center, size: 100, color: Colors.blueAccent),
          const SizedBox(height: 20),
          const Text("Push Day", style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold)),
          const Text("3 Exercises | ~45 min", style: TextStyle(color: Colors.grey)),
          const SizedBox(height: 40),
          ElevatedButton(
            onPressed: _startWorkout,
            style: ElevatedButton.styleFrom(
              padding: const EdgeInsets.symmetric(horizontal: 50, vertical: 15),
              textStyle: const TextStyle(fontSize: 18),
            ),
            child: const Text("START WORKOUT"),
          ),
        ],
      ),
    );
  }

  Widget _buildPagedTrackingView() {
    return Column(
      children: [
        LinearProgressIndicator(
          value: (_currentPageIndex + 1) / exercises.length,
          backgroundColor: Colors.grey[300],
          color: Colors.blueAccent,
          minHeight: 8,
        ),
        Expanded(
          child: PageView.builder(
            controller: _pageController,
            physics: const NeverScrollableScrollPhysics(), // Disable swiping to force button use
            onPageChanged: (index) => setState(() => _currentPageIndex = index),
            itemCount: exercises.length,
            itemBuilder: (context, index) => _buildExercisePage(index),
          ),
        ),
        _buildNavigationButtons(),
      ],
    );
  }

  Widget _buildExercisePage(int index) {
    final exercise = exercises[index];
    return Padding(
      padding: const EdgeInsets.all(24.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(exercise['tier'].toUpperCase(), 
               style: const TextStyle(color: Colors.blueAccent, fontWeight: FontWeight.bold, letterSpacing: 1.5)),
          Text(exercise['name'], style: const TextStyle(fontSize: 32, fontWeight: FontWeight.bold)),
          const SizedBox(height: 30),
          _buildSetHeader(),
          Expanded(
            child: ListView(
              children: [
                ...List.generate(exercise['sets'].length, (setIndex) => _buildSetRow(setIndex + 1)),
                const SizedBox(height: 20),
                Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    IconButton(
                      onPressed: () => _removeSet(index), 
                      icon: const Icon(Icons.remove_circle_outline, color: Colors.redAccent)
                    ),
                    const Text("Adjust Sets", style: TextStyle(fontWeight: FontWeight.w500)),
                    IconButton(
                      onPressed: () => _addSet(index), 
                      icon: const Icon(Icons.add_circle_outline, color: Colors.green)
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildNavigationButtons() {
    bool isLastPage = _currentPageIndex == exercises.length - 1;

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        boxShadow: [BoxShadow(color: Colors.black.withOpacity(0.05), blurRadius: 10, offset: const Offset(0, -5))],
      ),
      child: Row(
        children: [
          if (_currentPageIndex > 0)
            Expanded(
              child: OutlinedButton(
                onPressed: () => _pageController.previousPage(
                  duration: const Duration(milliseconds: 300), 
                  curve: Curves.easeInOut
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
                backgroundColor: isLastPage ? Colors.green : Colors.blueAccent,
                foregroundColor: Colors.white,
                padding: const EdgeInsets.symmetric(vertical: 15),
              ),
              onPressed: () {
                if (isLastPage) {
                  _finishWorkout();
                } else {
                  _pageController.nextPage(
                    duration: const Duration(milliseconds: 300), 
                    curve: Curves.easeInOut
                  );
                }
              },
              child: Text(isLastPage ? "FINISH WORKOUT" : "NEXT EXERCISE"),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSetHeader() {
    return const Padding(
      padding: EdgeInsets.only(bottom: 10),
      child: Row(
        children: [
          Expanded(flex: 1, child: Text("SET", style: TextStyle(fontWeight: FontWeight.bold, color: Colors.grey))),
          Expanded(flex: 2, child: Text("WEIGHT", textAlign: TextAlign.center, style: TextStyle(fontWeight: FontWeight.bold, color: Colors.grey))),
          Expanded(flex: 2, child: Text("REPS", textAlign: TextAlign.center, style: TextStyle(fontWeight: FontWeight.bold, color: Colors.grey))),
        ],
      ),
    );
  }

  Widget _buildSetRow(int setNum) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8.0),
      child: Row(
        children: [
          Expanded(flex: 1, child: CircleAvatar(radius: 15, backgroundColor: Colors.blue.withOpacity(0.1), child: Text("$setNum", style: const TextStyle(fontSize: 12)))),
          const SizedBox(width: 10),
          Expanded(
            flex: 2,
            child: TextField(
              keyboardType: TextInputType.number,
              textAlign: TextAlign.center,
              decoration: InputDecoration(
                hintText: "0",
                contentPadding: const EdgeInsets.symmetric(vertical: 10),
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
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
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
              ),
            ),
          ),
        ],
      ),
    );
  }
}