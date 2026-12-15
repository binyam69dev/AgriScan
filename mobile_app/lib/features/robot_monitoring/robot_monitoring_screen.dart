import 'package:material_ui/material_ui.dart';

import '../../core/constants/app_spacing.dart';
import '../../core/widgets/demo_data_banner.dart';
import '../../core/widgets/feature_placeholder.dart';

/// Robot Monitoring — read-only view of the robot's link to the backend.
///
/// This screen deliberately exposes **no** actuators: no pump, motor, spray or
/// emergency-stop controls exist anywhere in the app. All data shown here will
/// be simulated until the robot reports through Flask.
class RobotMonitoringScreen extends StatelessWidget {
  const RobotMonitoringScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return const FeaturePlaceholder(
      icon: Icons.precision_manufacturing_outlined,
      title: 'Robot monitoring',
      description:
          'Live connection health between the robot, the Flask backend and this '
          'phone. Read-only by design.',
      bullets: <String>[
        'Connected, disconnected and unknown states',
        'Camera availability reported by the backend',
        'Last communication time and message status',
        'No motor, pump or spray controls',
      ],
      footer: Padding(
        padding: EdgeInsets.symmetric(horizontal: AppSpacing.xs),
        child: DemoDataBanner(),
      ),
    );
  }
}
