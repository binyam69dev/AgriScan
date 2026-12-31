import 'package:flutter/material.dart';
import 'package:agri_scan_mobile/theme.dart';
import 'package:agri_scan_mobile/widgets/agri_scan_header.dart';
import 'package:agri_scan_mobile/screens/crop_camera_screen.dart';
import 'package:agri_scan_mobile/screens/prediction_history_screen.dart';
import 'package:agri_scan_mobile/services/robot_communication_interface.dart';

/// AgriScan mobile dashboard — Phase 2.
///
/// Preserves the complete Phase 2 dashboard design with all seven sections.
/// All sections are UI placeholders. No live sensor data, hardware telemetry,
/// AI predictions, or backend integration is implemented.
class DashboardScreen extends StatelessWidget {
  final RobotCommunicationInterface robotCommunication;

  const DashboardScreen({
    super.key,
    required this.robotCommunication,
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: const AgriScanHeader(),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            EnvironmentalStatusSection(),
            const SizedBox(height: 16),
            RobotDroneStatusSection(),
            const SizedBox(height: 16),
            LiveCropViewSection(),
            const SizedBox(height: 16),
            RobotDroneControlSection(),
            const SizedBox(height: 16),
            CropHealthPredictionSection(
              onScanPressed: () {
                Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => CropCameraScreen(robotCommunication: robotCommunication),
                  ),
                );
              },
            ),
            const SizedBox(height: 16),
            NotificationsPreviewSection(),
            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }
}

// ---------------------------------------------------------------------------
// 2. Environmental Status
// ---------------------------------------------------------------------------

class EnvironmentalStatusSection extends StatelessWidget {
  const EnvironmentalStatusSection({super.key});

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Environmental Status',
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.bold,
                color: agriScanPrimaryGreen,
              ),
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                Expanded(child: _EnvCard(label: 'Temperature', unit: '°C', value: '—')),
                const SizedBox(width: 12),
                Expanded(child: _EnvCard(label: 'Humidity', unit: '%', value: '—')),
              ],
            ),
            const SizedBox(height: 12),
            Align(
              alignment: Alignment.centerLeft,
              child: Text(
                'No live sensor data available — backend integration pending.',
                style: TextStyle(fontSize: 12, color: agriScanDarkGreen.withOpacity(0.7)),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _EnvCard extends StatelessWidget {
  final String label;
  final String unit;
  final String value;

  const _EnvCard({
    required this.label,
    required this.unit,
    required this.value,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: agriScanAccentGreen.withOpacity(0.3)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 8),
          Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                value,
                style: const TextStyle(
                  fontSize: 32,
                  fontWeight: FontWeight.bold,
                  color: agriScanPrimaryGreen,
                ),
              ),
              const SizedBox(width: 4),
              Text(
                unit,
                style: TextStyle(fontSize: 16, color: agriScanDarkGreen.withOpacity(0.6)),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

// ---------------------------------------------------------------------------
// 3. Robot / Drone Status
// ---------------------------------------------------------------------------

class RobotDroneStatusSection extends StatelessWidget {
  const RobotDroneStatusSection({super.key});

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Robot / Drone Status',
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.bold,
                color: agriScanPrimaryGreen,
              ),
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                  decoration: BoxDecoration(
                    color: Colors.amber.withOpacity(0.15),
                    borderRadius: BorderRadius.circular(20),
                    border: Border.all(color: Colors.amber.withOpacity(0.5)),
                  ),
                  child: const Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(Icons.circle, size: 8, color: Colors.amber),
                      SizedBox(width: 6),
                      Text(
                        'Unavailable',
                        style: TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.w600,
                          color: Colors.amber,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 16),
                Expanded(
                  child: Text(
                    'Hardware integration not connected.',
                    style: TextStyle(
                      fontSize: 14,
                      color: agriScanDarkGreen.withOpacity(0.7),
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

// ---------------------------------------------------------------------------
// 4. Live Crop View
// ---------------------------------------------------------------------------

class LiveCropViewSection extends StatelessWidget {
  const LiveCropViewSection({super.key});

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Live Crop View',
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                    color: agriScanPrimaryGreen,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  'Camera integration pending — sample placeholder only.',
                  style: TextStyle(
                    fontSize: 12,
                    color: agriScanDarkGreen.withOpacity(0.7),
                  ),
                ),
              ],
            ),
          ),
          Container(
            height: 200,
            width: double.infinity,
            margin: const EdgeInsets.symmetric(horizontal: 16),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: agriScanAccentGreen.withOpacity(0.3)),
            ),
            child: const Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(Icons.image_not_supported, size: 48, color: agriScanAccentGreen),
                  SizedBox(height: 12),
                  Text(
                    'No live stream',
                    style: TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w600,
                      color: agriScanDarkGreen,
                    ),
                  ),
                  SizedBox(height: 4),
                  Text(
                    'Sample — not a live video feed',
                    style: TextStyle(fontSize: 12, color: agriScanDarkGreen),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),
        ],
      ),
    );
  }
}

// ---------------------------------------------------------------------------
// 5. Robot / Drone Control UI
// ---------------------------------------------------------------------------

class RobotDroneControlSection extends StatelessWidget {
  const RobotDroneControlSection({super.key});

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Robot / Drone Controls',
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.bold,
                color: agriScanPrimaryGreen,
              ),
            ),
            const SizedBox(height: 16),
            const Text(
              'Directional',
              style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600),
            ),
            const SizedBox(height: 12),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Column(
                  children: [
                    const SizedBox(height: 8),
                    _ControlButton(icon: Icons.arrow_upward, onPressed: null),
                    const SizedBox(height: 8),
                  ],
                ),
              ],
            ),
            const SizedBox(height: 8),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceEvenly,
              children: [
                _ControlButton(icon: Icons.arrow_back, onPressed: null),
                const _StopButton(),
                _ControlButton(icon: Icons.arrow_forward, onPressed: null),
              ],
            ),
            const SizedBox(height: 8),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Column(
                  children: [
                    const SizedBox(height: 8),
                    _ControlButton(icon: Icons.arrow_downward, onPressed: null),
                    const SizedBox(height: 8),
                  ],
                ),
              ],
            ),
            const SizedBox(height: 20),
            const Divider(),
            const SizedBox(height: 12),
            const Text(
              'Mode',
              style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600),
            ),
            const SizedBox(height: 8),
            DropdownButtonFormField<String>(
              decoration: const InputDecoration(
                border: OutlineInputBorder(),
                contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 14),
              ),
              items: const [
                DropdownMenuItem(value: 'idle', child: Text('Idle')),
                DropdownMenuItem(value: 'manual', child: Text('Manual')),
                DropdownMenuItem(value: 'auto', child: Text('Auto')),
              ],
              onChanged: null,
            ),
            const SizedBox(height: 16),
            const Text(
              'Speed',
              style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600),
            ),
            const SizedBox(height: 8),
            Slider(
              value: 0,
              min: 0,
              max: 100,
              divisions: 10,
              label: '0',
              onChanged: null,
              activeColor: agriScanPrimaryGreen,
            ),
            const SizedBox(height: 12),
            Align(
              alignment: Alignment.centerLeft,
              child: Text(
                'UI only — no movement commands sent to hardware.',
                style: TextStyle(
                  fontSize: 12,
                  color: agriScanDarkGreen.withOpacity(0.7),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _ControlButton extends StatelessWidget {
  final IconData icon;
  final VoidCallback? onPressed;

  const _ControlButton({required this.icon, this.onPressed});

  @override
  Widget build(BuildContext context) {
    return ElevatedButton.icon(
      onPressed: onPressed,
      icon: Icon(icon),
      label: const SizedBox.shrink(),
      style: ElevatedButton.styleFrom(
        backgroundColor: agriScanPrimaryGreen.withOpacity(0.3),
        foregroundColor: agriScanPrimaryGreen,
        padding: const EdgeInsets.all(16),
        shape: const CircleBorder(),
      ),
    );
  }
}

class _StopButton extends StatelessWidget {
  const _StopButton();

  @override
  Widget build(BuildContext context) {
    return ElevatedButton.icon(
      onPressed: null,
      icon: const Icon(Icons.stop),
      label: const Text('STOP'),
      style: ElevatedButton.styleFrom(
        backgroundColor: Colors.redAccent,
        foregroundColor: Colors.white,
        padding: const EdgeInsets.all(16),
        shape: const CircleBorder(),
      ),
    );
  }
}

// ---------------------------------------------------------------------------
// 6. Crop Health and Prediction Entry
// ---------------------------------------------------------------------------

class CropHealthPredictionSection extends StatelessWidget {
  final VoidCallback? onScanPressed;

  const CropHealthPredictionSection({super.key, this.onScanPressed});

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Crop Health & Prediction',
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.bold,
                color: agriScanPrimaryGreen,
              ),
            ),
            const SizedBox(height: 16),
            const Text(
              'AI image prediction entry point.',
              style: TextStyle(fontSize: 14, color: agriScanDarkGreen),
            ),
            const SizedBox(height: 16),
            SizedBox(
              width: double.infinity,
              child: OutlinedButton.icon(
                onPressed: onScanPressed,
                icon: const Icon(Icons.remove_red_eye),
                label: const Text('Scan Crop Image'),
                style: OutlinedButton.styleFrom(
                  foregroundColor: agriScanPrimaryGreen,
                  side: const BorderSide(color: agriScanPrimaryGreen),
                  padding: const EdgeInsets.symmetric(vertical: 16),
                ),
              ),
            ),
            const SizedBox(height: 12),
            Align(
              alignment: Alignment.centerLeft,
              child: Text(
                'Capture or select a crop image for AI prediction.',
                style: TextStyle(
                  fontSize: 12,
                  color: agriScanDarkGreen.withOpacity(0.7),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

// ---------------------------------------------------------------------------
// 7. Notifications Preview
// ---------------------------------------------------------------------------

class NotificationsPreviewSection extends StatelessWidget {
  const NotificationsPreviewSection({super.key});

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                const Text(
                  'Notifications',
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                    color: agriScanPrimaryGreen,
                  ),
                ),
                TextButton(
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) => const PredictionHistoryScreen(),
                      ),
                    );
                  },
                  child: const Text('View all'),
                ),
              ],
            ),
            const SizedBox(height: 12),
            _NotificationItem(
              title: 'Prediction Notifications',
              subtitle: 'View your prediction history and results.',
              time: '—',
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => const PredictionHistoryScreen(),
                  ),
                );
              },
            ),
            const Divider(height: 1),
            _NotificationItem(
              title: 'Notification Service',
              subtitle: 'Local notifications for completed crop predictions.',
              time: '—',
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => const PredictionHistoryScreen(),
                  ),
                );
              },
            ),
            const SizedBox(height: 8),
            Align(
              alignment: Alignment.centerLeft,
              child: Text(
                'Tap any item to open prediction history.',
                style: TextStyle(
                  fontSize: 12,
                  color: agriScanDarkGreen.withOpacity(0.7),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _NotificationItem extends StatelessWidget {
  final String title;
  final String subtitle;
  final String time;
  final VoidCallback? onTap;

  const _NotificationItem({
    required this.title,
    required this.subtitle,
    required this.time,
    this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return ListTile(
      contentPadding: EdgeInsets.zero,
      leading: const Icon(Icons.notifications_none, color: agriScanAccentGreen),
      title: Text(
        title,
        style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14),
      ),
      subtitle: Text(
        subtitle,
        style: TextStyle(fontSize: 12, color: agriScanDarkGreen.withOpacity(0.7)),
      ),
      trailing: Text(time, style: TextStyle(fontSize: 11, color: agriScanDarkGreen.withOpacity(0.5))),
      onTap: onTap,
    );
  }
}
