import 'package:flutter/material.dart';

/// This widget displays the start workout screen with workout details and action buttons.
/// Users can view today's workout information and initiate or explore exercises.
class StartWorkoutScreen extends StatelessWidget {
  const StartWorkoutScreen({super.key});

  @override
  Widget build(BuildContext context) {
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
            // --- HEADER: Today's Workout ---
            const Text(
              "Today's Workout",
              style: TextStyle(
                fontSize: 28,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 16),

            // --- WORKOUT CARD: Displays workout details ---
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
                    // Workout title
                    const Text(
                      "Upper Body Strength",
                      style: TextStyle(
                        fontSize: 20,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    const SizedBox(height: 8),

                    // Estimated duration with icon
                    Row(
                      children: const [
                        Icon(Icons.timer, size: 18),
                        SizedBox(width: 6),
                        Text("Estimated Time: 45 min"),
                      ],
                    ),

                    const SizedBox(height: 12),

                    // Muscle groups section header
                    const Text(
                      "Muscle Groups",
                      style: TextStyle(
                        fontWeight: FontWeight.w500,
                      ),
                    ),

                    const SizedBox(height: 8),

                    // Muscle group chips
                    Wrap(
                      spacing: 8,
                      children: const [
                        Chip(label: Text("Chest")),
                        Chip(label: Text("Shoulders")),
                        Chip(label: Text("Triceps")),
                      ],
                    ),
                  ],
                ),
              ),
            ),

            const Spacer(),

            // --- ACTION BUTTONS: Primary and secondary actions ---
            // Primary action: Start the workout
            SizedBox(
              width: double.infinity,
              height: 56,
              child: ElevatedButton(
                onPressed: () {
                  // TODO: Navigate to Workout Screen
                },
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

            // Secondary action: View available exercises
            SizedBox(
              width: double.infinity,
              height: 48,
              child: OutlinedButton(
                onPressed: () {
                  // TODO: Show exercise list
                },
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
}
