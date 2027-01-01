import 'dart:async';

import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:agri_scan_mobile/theme.dart';
import 'package:agri_scan_mobile/widgets/agri_scan_header.dart';
import 'package:agri_scan_mobile/services/robot_communication_interface.dart';
import 'package:agri_scan_mobile/services/robot_autonomy_service.dart';
import 'package:agri_scan_mobile/services/history_service.dart';
import 'package:agri_scan_mobile/services/notification_service.dart';
import 'package:agri_scan_mobile/models/robot_workflow_state.dart';

/// Robot / Drone Monitoring screen — Phase 6.
///
/// Displays live telemetry from the simulated ESP32/ESP32-CAM hardware.
/// All values are simulated and clearly labeled. No hardware integration exists.
///
/// Phase 6 additions:
/// - Granular movement status (forward/backward/turning/stopped/unknown)
/// - Pump status as read-only telemetry
/// - Enhanced connection states (connecting/connected/disconnected/error/lost communication)
/// - Telemetry freshness detection with stale indication and notification
/// - Robot health summary dashboard (Healthy/Warning/Critical/Unknown)
/// - Battery monitoring with safe handling of unavailable or invalid readings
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

  /// Whether telemetry is currently considered stale.
  bool _isStale = false;

  /// Whether a stale notification has been shown for the current stale episode.
  bool _staleNotified = false;

  /// Timer that fires when telemetry goes stale.
  Timer? _staleTimer;

  /// Threshold after which telemetry is considered stale.
  static const Duration _staleThreshold = Duration(seconds: 10);

  /// Minimum battery level considered healthy.
  static const double _healthyBatteryThreshold = 20.0;

  /// Minimum battery level considered critical.
  static const double _criticalBatteryThreshold = 10.0;

  /// Inspection state — tracks whether an inspection is active.
  InspectionStatus? _inspectionStatus;

  /// Whether an inspection request is in flight.
  bool _isInspecting = false;

  /// Error message from a failed inspection.
  String? _inspectionError;

  /// Whether an emergency stop request is in flight.
  bool _isEmergencyStopping = false;

  /// Robot autonomy service for running inspections.
  RobotAutonomyService? _autonomyService;

  /// History service for saving robot predictions.
  HistoryService? _historyService;

  /// Connection status text derived from the latest telemetry.
  String get _connectionStatusText {
    if (_telemetry == null) return 'Disconnected';
    return _telemetry!.connectionStatus;
  }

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

  /// Health summary based on available telemetry.
  ///
  /// States:
  /// - Healthy: connected, fresh telemetry, robot not in error, battery above threshold
  /// - Warning: disconnected or stale telemetry, or robot in error, or battery low
  ///   but above critical
  ///   Critical: connection error, battery at or below critical, or autonomous
  ///   mode active with robot error
  ///   Unknown: no telemetry received yet
  String get _healthSummary {
    if (_telemetry == null) return 'Unknown';

    final telemetry = _telemetry!;

    // No telemetry received yet
    if (telemetry.timestamp.isEmpty) return 'Unknown';

    // Connection error is critical
    if (telemetry.connectionStatus == 'error') return 'Critical';

    // Battery at or below critical is critical
    if (telemetry.batteryLevel! <= _criticalBatteryThreshold) return 'Critical';

    // Robot in error is critical
    if (telemetry.robotStatus == 'error') return 'Critical';

    // Stale telemetry or disconnected is warning
    if (_isStale || telemetry.connectionStatus == 'disconnected') return 'Warning';

    // Battery low but above critical is warning
    if (telemetry.batteryLevel! <= _healthyBatteryThreshold) return 'Warning';

    // Robot status error is already handled above; anything else is healthy
    return 'Healthy';
  }

  Color get _healthColor {
    switch (_healthSummary) {
      case 'Healthy':
        return agriScanPrimaryGreen;
      case 'Warning':
        return Colors.amber;
      case 'Critical':
        return Colors.red;
      case 'Unknown':
      default:
        return Colors.grey;
    }
  }

  /// Movement direction derived from telemetry, with Unknown fallback.
  String get _movementStatusText {
    if (_telemetry == null) return 'Unknown';
    switch (_telemetry!.movementDirection) {
      case MovementDirection.forward:
        return 'Forward';
      case MovementDirection.backward:
        return 'Backward';
      case MovementDirection.left:
        return 'Turning Left';
      case MovementDirection.right:
        return 'Turning Right';
      case MovementDirection.stop:
        return 'Stopped';
      case null:
        return 'Unknown';
    }
  }

  /// Pump status from read-only telemetry.
  String get _pumpStatusText {
    if (_telemetry == null) return '—';
    return _telemetry!.pumpState == 'on' ? 'On' : 'Off';
  }

  Color get _pumpStatusColor {
    if (_telemetry == null) return Colors.grey;
    return _telemetry!.pumpState == 'on' ? Colors.amber : agriScanPrimaryGreen;
  }

  /// Battery status text with safe handling of unavailable readings.
  String get _batteryStatusText {
    if (_telemetry == null || _telemetry!.batteryLevel == null) return '—';
    final level = _telemetry!.batteryLevel!;
    if (level < 0 || level > 100) return 'Invalid';
    return '${level.toStringAsFixed(0)}%';
  }

  @override
  void initState() {
    super.initState();
    widget.robotCommunication.connect();
    _autonomyService = RobotAutonomyService(
      robotCommunication: widget.robotCommunication,
    );
    _initHistoryService();
    _telemetrySubscription = widget.robotCommunication.subscribeToTelemetry().listen((telemetry) {
      if (!mounted) return;
      setState(() {
        _telemetry = telemetry;

        // Determine staleness based on the telemetry's embedded timestamp,
        // not when Flutter received it. This correctly handles simulated
        // timestamps that may be far in the past.
        final telemetryTimestamp = DateTime.parse(telemetry.timestamp);
        final telemetryAge = DateTime.now().difference(telemetryTimestamp);

        if (telemetryAge > _staleThreshold) {
          // Already stale on arrival
          _isStale = true;
          _staleNotified = false;
          _staleTimer?.cancel();
          if (!_staleNotified) {
            _staleNotified = true;
            _notifyStaleTelemetry();
          }
        } else {
          // Fresh telemetry - clear stale state and schedule next staleness check
          _isStale = false;
          _staleNotified = false;
          _staleTimer?.cancel();
          _staleTimer = Timer(_staleThreshold - telemetryAge, () {
            if (!mounted) return;
            setState(() {
              _isStale = true;
            });
            // Show one notification for this stale episode
            if (!_staleNotified) {
              _staleNotified = true;
              _notifyStaleTelemetry();
            }
          });
        }
      });
    });

    _initHistoryService();
  }

  @override
  void dispose() {
    _staleTimer?.cancel();
    _telemetrySubscription?.cancel();
    super.dispose();
  }

  Future<void> _initHistoryService() async {
    final prefs = await SharedPreferences.getInstance();
    if (!mounted) return;
    setState(() {
      _historyService = HistoryService(prefs);
    });
  }

  /// Sends a stale telemetry notification.
  ///
  /// Uses the existing NotificationService which degrades gracefully when
  /// notifications are unavailable. Never throws.
  Future<void> _notifyStaleTelemetry() async {
    await NotificationService.instance.showPredictionNotification(
      label: 'Stale Telemetry',
      confidence: null,
      provider: 'robot',
      isUncertain: false,
      imagePath: null,
      timestamp: DateTime.now(),
    );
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

  /// Request an inspection from the ESP8266 controller via ESP32-CAM capture.
  ///
  /// Runs the full inspection workflow: request capture → upload to Flask →
  /// receive prediction → forward to ESP8266 → save to history.
  Future<void> _runInspection() async {
    if (_isInspecting) return;

    setState(() {
      _isInspecting = true;
      _inspectionError = null;
      _inspectionStatus = null;
    });

    try {
      final result = await _autonomyService!.runAutonomousInspection();

      if (!mounted) return;

      setState(() {
        _isInspecting = false;
        _inspectionStatus = InspectionStatus(
          inspectionId: result.inspectionId ?? 0,
          state: result.state.name,
          active: false,
          prediction: result.prediction,
        );
      });

      // Save successful robot predictions to local history
      if (result.state == WorkflowState.completed &&
          result.prediction != null &&
          _historyService != null) {
        await _historyService!.savePrediction(
          label: result.prediction!.label!,
          confidence: result.prediction!.confidence,
          provider: result.prediction!.provider,
          isUncertain: result.prediction!.isUncertain,
          imageFile: null,
          source: 'robot',
        );
      }
    } on Exception catch (e) {
      if (!mounted) return;
      setState(() {
        _isInspecting = false;
        _inspectionError = e.toString();
      });
    }
  }

  /// Requests an emergency stop from the ESP-12E controller.
  ///
  /// Stops motors and pump, and maintains the emergency-stop latch
  /// until an explicit safe reset. Flutter cannot guarantee a physical
  /// stop without controller confirmation.
  Future<void> _sendEmergencyStop() async {
    if (_isEmergencyStopping) return;

    setState(() {
      _isEmergencyStopping = true;
      _inspectionError = null;
    });

    try {
      await widget.robotCommunication.emergencyStop();

      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Emergency stop requested'),
          backgroundColor: Colors.red,
        ),
      );
    } on Exception catch (e) {
      if (!mounted) return;
      setState(() {
        _inspectionError = 'Emergency stop failed: $e';
      });
    } finally {
      if (mounted) {
        setState(() {
          _isEmergencyStopping = false;
        });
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
            // Health Summary Dashboard
            _HealthSummaryCard(
              health: _healthSummary,
              color: _healthColor,
            ),
            const SizedBox(height: 16),
            // Connection Status
            _StatusCard(
              title: 'Connection',
              statusText: _connectionStatusText,
              statusColor: _telemetry != null && _telemetry!.connectionStatus == 'connected'
                  ? Colors.green
                  : Colors.amber,
              statusDescription:
                  'Connected to simulated ESP32-CAM via local simulator.',
              details: [
                'Connection: $_connectionStatusText',
                'Mode: Simulation',
                'Last update: ${_telemetry?.timestamp != null
                    ? _telemetry!.timestamp.substring(11, 19)
                    : '—'}',
                if (_isStale) 'Telemetry: STALE (no updates for ${_staleThreshold.inSeconds}s)',
              ],
            ),
            const SizedBox(height: 16),
            // Robot Status
            _StatusCard(
              title: 'Robot',
              statusText: _telemetry?.robotStatus ?? '—',
              statusColor: _robotStatusColor,
              statusDescription: 'Simulated robot status.',
              details: [
                'Connection: $_connectionStatusText',
                'Last inspection: ${_telemetry?.lastInspectionLocation ?? '—'}',
                'Autonomous: ${_telemetry?.autonomousMode == true ? 'Yes' : 'No'}',
              ],
            ),
            const SizedBox(height: 16),
            // Movement Status
            _StatusCard(
              title: 'Movement',
              statusText: _movementStatusText,
              statusColor: _movementStatusText == 'Unknown'
                  ? Colors.grey
                  : agriScanPrimaryGreen,
              statusDescription: 'Simulated movement status from telemetry.',
              details: [
                'Direction: $_movementStatusText',
                'Left motor: ${_telemetry?.leftMotorActive == true ? 'Active' : 'Inactive'}',
                'Right motor: ${_telemetry?.rightMotorActive == true ? 'Active' : 'Inactive'}',
              ],
            ),
            const SizedBox(height: 16),
            // Pump Status (read-only telemetry)
            _StatusCard(
              title: 'Pump',
              statusText: _pumpStatusText,
              statusColor: _pumpStatusColor,
              statusDescription: 'Read-only telemetry. Flutter does not control the pump.',
              details: [
                'State: ${_telemetry?.pumpState ?? '—'}',
                'Source: Controller telemetry (read-only)',
                'Control: Controller-owned (autonomous only)',
              ],
            ),
            const SizedBox(height: 16),
            // Inspection Status & Request
            _InspectionCard(
              inspectionStatus: _inspectionStatus,
              isInspecting: _isInspecting,
              inspectionError: _inspectionError,
              onRequestInspection: _runInspection,
            ),
            const SizedBox(height: 16),
            // Battery Status
            _StatusCard(
              title: 'Battery',
              statusText: _batteryStatusText,
              statusColor: _batteryStatusColor,
              statusDescription: 'Simulated value only.',
              details: [
                'Level: ${_batteryStatusText}',
                'Source: Simulation',
                if (_telemetry != null &&
                    (_telemetry!.batteryLevel! < 0 ||
                        _telemetry!.batteryLevel! > 100))
                  'Warning: Battery reading outside valid range (0-100)',
              ],
            ),
            const SizedBox(height: 16),
            // Drone Status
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
            _EmergencyStopCard(
              onEmergencyStop: _sendEmergencyStop,
              isEmergencyStopping: _isEmergencyStopping,
            ),
            const SizedBox(height: 24),
            _DisclaimerCard(),
          ],
        ),
      ),
    );
  }

  Color get _batteryStatusColor {
    if (_telemetry == null || _telemetry!.batteryLevel == null) return Colors.grey;
    final level = _telemetry!.batteryLevel!;
    if (level < 0 || level > 100) return Colors.grey;
    if (level <= _criticalBatteryThreshold) return Colors.red;
    if (level <= _healthyBatteryThreshold) return Colors.amber;
    return agriScanPrimaryGreen;
  }
}

/// Health summary dashboard card.
class _HealthSummaryCard extends StatelessWidget {
  final String health;
  final Color color;

  const _HealthSummaryCard({
    required this.health,
    required this.color,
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
                const Text(
                  'Robot Health',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    color: agriScanPrimaryGreen,
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: color.withOpacity(0.15),
                    borderRadius: BorderRadius.circular(20),
                    border: Border.all(color: color.withOpacity(0.5)),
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
                        health,
                        style: TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                          color: color,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              _healthDescription(health),
              style: TextStyle(
                fontSize: 13,
                color: agriScanDarkGreen.withOpacity(0.7),
              ),
            ),
            const SizedBox(height: 12),
            ..._healthDetails(health).map(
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

  String _healthDescription(String health) {
    switch (health) {
      case 'Healthy':
        return 'All systems nominal. Telemetry is fresh and within expected ranges.';
      case 'Warning':
        return 'Attention needed. One or more telemetry values are outside expected ranges.';
      case 'Critical':
        return 'Critical condition. Immediate attention recommended.';
      case 'Unknown':
      default:
        return 'Insufficient telemetry data to determine health status.';
    }
  }

  List<String> _healthDetails(String health) {
    switch (health) {
      case 'Healthy':
        return [
          'Connection: Stable',
          'Telemetry: Fresh',
          'Robot status: Normal',
          'Battery: Above threshold',
        ];
      case 'Warning':
        return [
          'Check connection and telemetry freshness',
          'Review battery level',
          'Review robot status for errors',
        ];
      case 'Critical':
        return [
          'Connection error or critical battery',
          'Robot may be in error state',
          'Review telemetry immediately',
        ];
      case 'Unknown':
      default:
        return [
          'No telemetry data received yet',
          'Ensure robot communication is active',
          'Wait for first telemetry update',
        ];
    }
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
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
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
          crossAxisAlignment: CrossAxisAlignment.stretch,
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
                'Movement commands sent to the simulator. '
                'Manual movement requires controller authorization.',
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

/// Emergency stop card — sends emergency stop to the controller.
class _EmergencyStopCard extends StatelessWidget {
  final VoidCallback? onEmergencyStop;
  final bool isEmergencyStopping;

  const _EmergencyStopCard({
    this.onEmergencyStop,
    this.isEmergencyStopping = false,
  });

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
                onPressed: isEmergencyStopping ? null : onEmergencyStop,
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
                'Emergency stop stops motors and pump. '
                'ESP-12E firmware enforces the stop latch '
                'until a safe reset.',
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

/// Inspection status and request card.
///
/// Displays the current inspection state and allows requesting a new
/// inspection via the ESP8266 controller → ESP32-CAM → Flask pipeline.
class _InspectionCard extends StatelessWidget {
  final InspectionStatus? inspectionStatus;
  final bool isInspecting;
  final String? inspectionError;
  final VoidCallback? onRequestInspection;

  const _InspectionCard({
    required this.inspectionStatus,
    required this.isInspecting,
    required this.inspectionError,
    required this.onRequestInspection,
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
                const Text(
                  'Inspection',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    color: agriScanPrimaryGreen,
                  ),
                ),
                if (isInspecting)
                  const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  ),
              ],
            ),
            const SizedBox(height: 12),
            if (inspectionError != null) ...[
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.red.withOpacity(0.1),
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: Colors.red.withOpacity(0.5)),
                ),
                child: Text(
                  'Error: $inspectionError',
                  style: const TextStyle(
                    fontSize: 12,
                    color: Colors.red,
                  ),
                ),
              ),
              const SizedBox(height: 12),
            ],
            Row(
              children: [
                const Text(
                  'Inspection ID: ',
                  style: TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                    color: agriScanDarkGreen,
                  ),
                ),
                Text(
                  inspectionStatus?.inspectionId.toString() ?? '—',
                  style: const TextStyle(
                    fontSize: 14,
                    color: agriScanDarkGreen,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Row(
              children: [
                const Text(
                  'State: ',
                  style: TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                    color: agriScanDarkGreen,
                  ),
                ),
                Text(
                  inspectionStatus?.state ?? '—',
                  style: const TextStyle(
                    fontSize: 14,
                    color: agriScanDarkGreen,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton.icon(
                onPressed: isInspecting ? null : onRequestInspection,
                icon: isInspecting
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.camera_alt),
                label: Text(
                  isInspecting ? 'Inspecting...' : 'Request Inspection',
                ),
                style: ElevatedButton.styleFrom(
                  backgroundColor: agriScanPrimaryGreen,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 16),
                ),
              ),
            ),
            const SizedBox(height: 16),
            if (inspectionStatus?.prediction != null) ...[
              const Text(
                'Prediction Result',
                style: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.bold,
                  color: agriScanPrimaryGreen,
                ),
              ),
              const SizedBox(height: 8),
              _PredictionResultRow(
                label: 'Label',
                value: inspectionStatus!.prediction!.label ?? '—',
              ),
              const SizedBox(height: 8),
              _PredictionResultRow(
                label: 'Confidence',
                value: inspectionStatus!.prediction!.confidence != null
                    ? '${(inspectionStatus!.prediction!.confidence! * 100).toStringAsFixed(1)}%'
                    : '—',
              ),
              const SizedBox(height: 8),
              _PredictionResultRow(
                label: 'Provider',
                value: inspectionStatus!.prediction!.provider ?? '—',
              ),
              const SizedBox(height: 8),
              _PredictionResultRow(
                label: 'Uncertainty',
                value: inspectionStatus!.prediction!.isUncertain == true
                    ? 'Yes'
                    : 'No',
              ),
              const SizedBox(height: 8),
              if (inspectionStatus!.prediction!.isUncertain == true)
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.amber.withOpacity(0.1),
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: Colors.amber.withOpacity(0.5)),
                  ),
                  child: const Text(
                    'This prediction is uncertain. Consider reviewing the result.',
                    style: TextStyle(
                      fontSize: 12,
                      color: Colors.amber,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
            ],
          ],
        ),
      ),
    );
  }
}

/// A single prediction result row.
class _PredictionResultRow extends StatelessWidget {
  final String label;
  final String value;

  const _PredictionResultRow({
    required this.label,
    required this.value,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        SizedBox(
          width: 120,
          child: Text(
            label,
            style: TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w600,
              color: agriScanDarkGreen.withOpacity(0.7),
            ),
          ),
        ),
        const SizedBox(width: 16),
        Expanded(
          child: Container(
            padding: const EdgeInsets.symmetric(vertical: 8, horizontal: 12),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(8),
              border: Border.all(color: agriScanAccentGreen.withOpacity(0.3)),
            ),
            child: Text(
              value,
              style: const TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.bold,
                color: agriScanPrimaryGreen,
              ),
            ),
          ),
        ),
      ],
    );
  }
}
