import 'package:material_ui/material_ui.dart';

import '../../core/widgets/feature_placeholder.dart';

/// Disease Detection — pick or capture a leaf image and submit it for analysis.
///
/// Image selection, upload and the mocked prediction flow arrive in a later
/// stage. No prediction is presented as a real AI result in this build.
class DetectionScreen extends StatelessWidget {
  const DetectionScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return const FeaturePlaceholder(
      icon: Icons.center_focus_strong_outlined,
      title: 'Disease detection',
      description:
          'Select a leaf photo from the gallery or take a new one, then send it '
          'to the backend for a healthy, diseased or uncertain verdict.',
      bullets: <String>[
        'Gallery picker and camera capture with preview',
        'Upload to POST /api/predict with progress states',
        'Confidence percentage and an explicit uncertain state',
        'Clear retry action after a failed analysis',
      ],
    );
  }
}
