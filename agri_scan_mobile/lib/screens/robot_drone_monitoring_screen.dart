import 'dart:async';

import 'package:flutter/material.dart';
import 'package:agri_scan_mobile/theme.dart';
import 'package:agri_scan_mobile/widgets/agri_scan_header.dart';
import 'package:agri_scan_mobile/services/robot_communication_interface.dart';

/// Robot / Drone Monitoring screen — Phase 5.
///
/// Displays live telemetry from the simulated ESP32/ESP32-CAM hardware.
/// All values are simulated and clearly labeled. No hardware integration exists.
class RobotDroneMonitoringScreen extends StatefulWidget {
  final RobotCommunicationInterface robotCommunication;

  const RobotDroneMonitoringScreen({
    super.key,
    required this.robotCommunication,
  });

  @override
  State<RobotDroneMonitoringScreen> createState() => _RobotDroneMonitoringScreenState();
}

class _RobotDroneMonitoringScreenState extends State<RobotDroneMonitoringScreen> {
  StreamSubscription<RobotTelemetry>? _telemetrySubscription;
  RobotTelemetry? _telemetry;

  /// Connection status text derived from the latest telemetry.
  String get _connectionStatusText => _telemetry?.connectionStatus ?? 'Disconnected';

  /// Status color based on robot status.
  Color get _robotStatusColor {
    switch (_telemetry?.robotStatus) {
      case 'moving':
        return agriScanPrimaryGreen;
      case 'spraying':
        return Colors.amber;
      case 'error':
        return Colors.red;
      default:
        return Colors.grey;
    }
  }

  @override
  void initState() {
    super.initState();
    widget.robotCommunication.connect();
    _telemetrySubscription = widget.robotCommunication.subscribeToTelemetry().listen((telemetry) {
      if (!mounted) return;
      setState(() {
        _telemetry = telemetry;
      });
    });
  }

  @override
  void dispose() {
    _telemetrySubscription?.cancel();
    super.dispose();
  }

  Future<void> _sendMovementCommand(MovementDirection direction) async {
    try {
      await widget.robotCommunication.sendMovementCommand(direction);
    } on Exception catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Movement command failed: $e')),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: const AgriScanHeader(),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'Robot / Drone Monitoring',
              style: TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.bold,
                color: agriScanPrimaryGreen,
              ),
            ),
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: Colors.amber.withOpacity(0.1),
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: Colors.amber.withOpacity(0.5)),
              ),
              child: Row(
                children: [
                  const Icon(
                    Icons.info_outline,
                    size: 20,
                    color: Colors.amber,
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      'Simulation mode — all values are simulated. '
                      'No hardware integration.',
                      style: TextStyle(
                        fontSize: 13,
                        fontWeight: FontWeight.w600,
                        color: Colors.amber.shade800,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),
            _StatusCard(
              title: 'Connection',
              statusText: _connectionStatusText,
              statusColor: _telemetry?.connectionStatus == 'connected' ? Colors.green : Colors.amber,
              statusDescription:
                  'Connected to simulated ESP32-CAM via local simulator.',
              details: [
                'Connection: $_connectionStatusText',
                'Mode: Simulation',
                'Last update: ${_telemetry?.timestamp ?? '—'}',
              ],
            ),
            const SizedBox(height: 16),
            _StatusCard(
              title: 'Robot',
              statusText: _telemetry?.robotStatus ?? '—',
              statusColor: _robotStatusColor,
              statusDescription: 'Simulated robot status.',
              details: [
                'Connection: $_connectionStatusText',
                'Last inspection: ${_telemetry?.lastInspectionLocation ?? '—'}',
              ],
            ),
            const SizedBox(height: 16),
            _StatusCard(
              title: 'Drone',
              statusText: 'Simulated',
              statusColor: Colors.amber,
              statusDescription:
                  'Not connected to physical hardware.',
              details: [
                'Connection: $_connectionStatusText',
                'Mode: Idle',
                'Last update: —',
              ],
            ),
            const SizedBox(height: 16),
            _StatusCard(
              title: 'Battery',
              statusText: '${_telemetry?.batteryLevel?.toStringAsFixed(0)}%',
              statusColor: agriScanPrimaryGreen,
              statusDescription: 'Simulated value only.',
              details: [
                'Level: ${_telemetry?.batteryLevel?.toStringAsFixed(0)}%',
                'Source: Simulation',
              ],
            ),
            const SizedBox(height: 16),
            _StatusCard(
              title: 'Sensor Readings',
              statusText: 'Simulated',
              statusColor: Colors.amber,
              statusDescription: 'Simulated values only.',
              details: [
                'Temperature: 22.5°C',
                'Humidity: 45%',
                'Source: Simulation',
              ],
            ),
            const SizedBox(height: 24),
            _CameraPlaceholderCard(),
            const SizedBox(height: 24),
            _ControlsCard(
              onForward: () => _sendMovementCommand(MovementDirection.forward),
              onBackward: () => _sendMovementCommand(MovementDirection.backward),
              onLeft: () => _sendMovementCommand(MovementDirection.left),
              onRight: () => _sendMovementCommand(MovementDirection.right),
              onStop: () => _sendMovementCommand(MovementDirection.stop),
            ),
            const SizedBox(height: 24),
            _EmergencyStopCard(),
            const SizedBox(height: 24),
            _DisclaimerCard(),
          ],
        ),
      ),
    );
  }
}

/// Status card showing a simulated component status.
class _StatusCard extends StatelessWidget {
  final String title;
  final String statusText;
  final Color statusColor;
  final String statusDescription;
  final List<String> details;

  const _StatusCard({
    required this.title,
    required this.statusText,
    required this.statusColor,
    required this.statusDescription,
    required this.details,
  });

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
                Text(
                  title,
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    color: agriScanPrimaryGreen,
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 8,
                    vertical: 4,
                  ),
                  decoration: BoxDecoration(
                    color: statusColor.withOpacity(0.15),
                    borderRadius: BorderRadius.circular(20),
                    border: Border.all(color: statusColor.withOpacity(0.5)),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Icon(
                        Icons.circle,
                        size: 8,
                        color: Colors.amber,
                      ),
                      const SizedBox(width: 6),
                      Text(
                        statusText,
                        style: TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                          color: statusColor,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              statusDescription,
              style: TextStyle(
                fontSize: 13,
                color: agriScanDarkGreen.withOpacity(0.7),
              ),
            ),
            const SizedBox(height: 12),
            ...details.map(
              (detail) => Padding(
                padding: const EdgeInsets.only(bottom: 6),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const SizedBox(width: 20),
                    Expanded(
                      child: Text(
                        detail,
                        style: const TextStyle(
                          fontSize: 12,
                          color: agriScanDarkGreen,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Camera placeholder card — no live stream.
class _CameraPlaceholderCard extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Camera Stream',
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.bold,
                color: agriScanPrimaryGreen,
              ),
            ),
            const SizedBox(height: 16),
            Container(
              height: 200,
              width: double.infinity,
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: agriScanAccentGreen.withOpacity(0.3)),
              ),
              child: const Center(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Icon(
                      Icons.videocam_off,
                      size: 48,
                      color: agriScanAccentGreen,
                    ),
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
                      'Simulation only — no camera hardware.',
                      style: TextStyle(
                        fontSize: 12,
                        color: agriScanDarkGreen,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Controls card — sends movement commands to the simulator.
class _ControlsCard extends StatelessWidget {
  final VoidCallback? onForward;
  final VoidCallback? onBackward;
  final VoidCallback? onLeft;
  final VoidCallback? onRight;
  final VoidCallback? onStop;

  const _ControlsCard({
    this.onForward,
    this.onBackward,
    this.onLeft,
    this.onRight,
    this.onStop,
  });

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Movement Controls',
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.bold,
                color: agriScanPrimaryGreen,
              ),
            ),
            const SizedBox(height: 16),
            const Text(
              'Directional',
              style: TextStyle(
                fontSize: 14,
                fontWeight: FontWeight.w600,
              ),
            ),
            const SizedBox(height: 12),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Column(
                  children: [
                    const SizedBox(height: 8),
                    _ControlButton(
                      icon: Icons.arrow_upward,
                      onPressed: onForward,
                    ),
                    const SizedBox(height: 8),
                  ],
                ),
              ],
            ),
            const SizedBox(height: 8),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceEvenly,
              children: [
                _ControlButton(
                  icon: Icons.arrow_back,
                  onPressed: onLeft,
                ),
                _StopButton(onPressed: onStop),
                _ControlButton(
                  icon: Icons.arrow_forward,
                  onPressed: onRight,
                ),
              ],
            ),
            const SizedBox(height: 8),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Column(
                  children: [
                    const SizedBox(height: 8),
                    _ControlButton(
                      icon: Icons.arrow_downward,
                      onPressed: onStop,
                    ),
                    const SizedBox(height: 8),
                  ],
                ),
              ],
            ),
            const SizedBox(height: 16),
            Align(
              alignment: Alignment.centerLeft,
              child: Text(
                'Movement commands sent to the simulator.',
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

/// Directional control button — disabled.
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

/// Stop button.
class _StopButton extends StatelessWidget {
  final VoidCallback? onPressed;

  const _StopButton({this.onPressed});

  @override
  Widget build(BuildContext context) {
    return ElevatedButton.icon(
      onPressed: onPressed,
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

/// Emergency stop card — disabled with prominent disclaimer.
class _EmergencyStopCard extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Row(
              children: [
                Icon(
                  Icons.error_outline,
                  size: 20,
                  color: Colors.red,
                ),
                const SizedBox(width: 8),
                Text(
                  'Emergency Stop',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    color: Colors.red,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Container(
              width: double.infinity,
              child: ElevatedButton.icon(
                onPressed: null,
                icon: const Icon(Icons.stop),
                label: const Text('EMERGENCY STOP'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: Colors.red,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 16),
                ),
              ),
            ),
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: Colors.red.withOpacity(0.1),
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: Colors.red.withOpacity(0.5)),
              ),
              child: const Text(
                'Simulation only — this button does not control '
                'any physical equipment. No hardware integration exists.',
                style: TextStyle(
                  fontSize: 12,
                  color: Colors.red,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Disclaimer card — prominent notice about simulation mode.
class _DisclaimerCard extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const Icon(
                  Icons.info,
                  size: 20,
                  color: agriScanPrimaryGreen,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    'Important Notice',
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                      color: agriScanPrimaryGreen,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Text(
              'All values displayed on this screen are simulated. '
              'There is no connection to any physical robot, drone, '
              'sensor, or actuator. No movement commands, emergency '
              'stop actions, or hardware control signals are sent '
              'to any device. This screen is for interface '
              'demonstration purposes only.',
              style: TextStyle(
                fontSize: 13,
                color: agriScanDarkGreen.withOpacity(0.8),
                height: 1.5,
              ),
            ),
          ],
        ),
      ),
    );
  }
}