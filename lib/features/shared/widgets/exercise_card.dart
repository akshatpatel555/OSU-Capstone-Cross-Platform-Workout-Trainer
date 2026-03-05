// lib/features/shared/widgets/exercise_card.dart
import 'package:flutter/material.dart';

class ExerciseCard extends StatelessWidget {
  const ExerciseCard({
    super.key,
    required this.title,
    this.thumbnailUrl,
    this.onTap,
  });

  final String title;
  final String? thumbnailUrl;
  final VoidCallback? onTap;

  bool get _hasThumb => thumbnailUrl != null && thumbnailUrl!.trim().isNotEmpty;

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: InkWell(
        onTap: onTap,
        child: Row(
          children: [
            // Fixed-size thumbnail area (prevents layout shifting)
            SizedBox(
              width: 110,
              height: 90,
              child: _hasThumb
                  ? ClipRRect(
                      borderRadius: BorderRadius.circular(8),
                      child: Image.network(
                        thumbnailUrl!,
                        fit: BoxFit.cover,
                        errorBuilder: (context, error, stackTrace) {
                          return _placeholder(context);
                        },
                      ),
                    )
                  : _placeholder(context),
            ),
            const SizedBox(width: 12),

            // Text area
            Expanded(
              child: Padding(
                padding: const EdgeInsets.symmetric(vertical: 12),
                child: Text(
                  title,
                  style: Theme.of(context).textTheme.titleMedium,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
            ),
            const SizedBox(width: 12),
          ],
        ),
      ),
    );
  }

  Widget _placeholder(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: Theme.of(context).colorScheme.surfaceContainerHighest,
        borderRadius: BorderRadius.circular(8),
      ),
      child: const Center(
        child: Icon(Icons.image_not_supported_outlined),
      ),
    );
  }
}
