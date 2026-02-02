import 'package:flutter/material.dart';
import 'package:personal_trainer_app/features/shared/widgets/color_card.dart';

class WorkoutPage extends StatelessWidget {
  const WorkoutPage({super.key});

  @override
  Widget build(BuildContext context) {
    return const Center(
      child: ColorCard(text: 'Workout'),
    );
  }
}