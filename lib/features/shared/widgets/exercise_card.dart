// lib/features/shared/widgets/exercise_card.dart
import 'package:flutter/material.dart';

class ExerciseCard extends StatelessWidget {
  const ExerciseCard({
    super.key,
    required this.title,
    this.thumbnailUrl,
    this.subtitle,
    this.sets,
    this.reps,
    this.onTap,
  });

  final String title;
  final String? thumbnailUrl;
  final String? subtitle;
  final int? sets;
  final int? reps;
  final VoidCallback? onTap;

  bool get _hasThumb => thumbnailUrl != null && thumbnailUrl!.trim().isNotEmpty;

  @override
  Widget build(BuildContext context) {
    final thumbSize = MediaQuery.of(context).size.width * 0.22;

    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      elevation: 2,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      child: InkWell(
        borderRadius: BorderRadius.circular(12),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(10),
          child: Row(
            children: [
              // Responsive thumbnail
              ClipRRect(
                borderRadius: BorderRadius.circular(8),
                child: SizedBox(
                  width: thumbSize.clamp(56.0, 72.0),
                  height: thumbSize.clamp(56.0, 72.0),
                  child: _hasThumb
                      ? Image.network(
                          thumbnailUrl!,
                          fit: BoxFit.cover,
                          errorBuilder: (_, __, ___) => _placeholder(context),
                        )
                      : _placeholder(context),
                ),
              ),
              const SizedBox(width: 12),

              // Text area
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      title,
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(
                            fontWeight: FontWeight.w600,
                          ),
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                    ),
                    if (sets != null && reps != null) ...[
                      const SizedBox(height: 4),
                      Text(
                        '$sets sets × $reps reps',
                        style: Theme.of(context).textTheme.bodySmall?.copyWith(
                              color: Colors.grey[600],
                            ),
                      ),
                    ],
                    if (subtitle != null) ...[
                      const SizedBox(height: 4),
                      Text(
                        subtitle!,
                        style: Theme.of(context).textTheme.bodySmall?.copyWith(
                              color: Colors.grey[600],
                            ),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ],
                  ],
                ),
              ),

              // Tap indicator
              const Icon(Icons.chevron_right, color: Colors.grey),
            ],
          ),
        ),
      ),
    );
  }

  Widget _placeholder(BuildContext context) {
    return Container(
      color: Theme.of(context).colorScheme.surfaceContainerHighest,
      child: Center(
        child: Icon(
          Icons.fitness_center,
          color: Theme.of(context).colorScheme.primary.withValues(alpha: 0.5),
          size: 32,
        ),
      ),
    );
  }
}