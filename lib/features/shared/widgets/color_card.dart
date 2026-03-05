// lib/features/shared/widgets/color_card.dart
import 'package:flutter/material.dart';

class ColorCard extends StatelessWidget {
  const ColorCard({super.key, required this.text});
  final String text;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final style = theme.textTheme.displayMedium!
        .copyWith(color: theme.colorScheme.onPrimary);

    return Card(
      color: theme.colorScheme.primary,
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Text(text, style: style),
      ),
    );
  }
}