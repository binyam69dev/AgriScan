import 'package:material_ui/material_ui.dart';

import '../../core/widgets/feature_placeholder.dart';

/// Detection History — every past scan with its classification and confidence.
class HistoryScreen extends StatelessWidget {
  const HistoryScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return const FeaturePlaceholder(
      icon: Icons.history,
      title: 'Detection history',
      description:
          'A chronological log of every analysed leaf, so a farmer can review '
          'what was found and when.',
      bullets: <String>[
        'List of detections with image thumbnails',
        'Disease label, confidence and timestamp',
        'Filters for healthy and diseased results',
        'Detail view plus empty and error states',
      ],
    );
  }
}
