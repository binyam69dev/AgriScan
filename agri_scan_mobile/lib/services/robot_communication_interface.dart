import 'package:agri_scan_mobile/models/prediction_response.dart';

/// Direction enum for robot movement commands.
enum MovementDirection {
  forward,
  backward,
  left,
  right,
  stop,
}

/// Response to a movement command sent to the robot.
class CommandResponse {
  final MovementDirection command;
  /// `'accepted'` or `'rejected'`.
  final String status;
  /// `'idle'`, `'moving'`, `'spraying'`, or `'error'`.
  final String robotStatus;
  /// ISO 8601 timestamp.
  final String timestamp;

  CommandResponse({
    required this.command,
    required this.status,
    required this.robotStatus,
    required this.timestamp,
  });
}

/// Result of a crop image capture request.
class ImageCaptureResult {
  final String imageId;
  /// Base64-encoded synthetic image bytes (simulator only).
  final String imageData;
  /// ISO 8601 timestamp.
  final String timestamp;
  /// Virtual inspection location (e.g., `Location_1`).
  final String location;

  ImageCaptureResult({
    required this.imageId,
    required this.imageData,
    required this.timestamp,
    required this.location,
  });
}

/// Response to a pump control request.
class PumpResponse {
  /// `'on'` or `'off'`.
  final String action;
  /// `'on'` or `'off'`.
  final String pumpState;
  /// ISO 8601 timestamp.
  final String timestamp;

  PumpResponse({
    required this.action,
    required this.pumpState,
    required this.timestamp,
  });
}

/// Robot-generated disease event.
class DiseaseEvent {
  final String eventId;
  final String location;
  final String label;
  final double confidence;
  final bool isUncertain;
  /// ISO 8601 timestamp.
  final String timestamp;
  /// `'robot'` distinguishes robot detections from manual scans.
  final String source;
  final bool pumpActivated;

  DiseaseEvent({
    required this.eventId,
    required this.location,
    required this.label,
    required this.confidence,
    required this.isUncertain,
    required this.timestamp,
    required this.source,
    required this.pumpActivated,
  });
}

/// Live robot telemetry pushed from the simulator to Flutter.
class RobotTelemetry {
  /// `'disconnected'`, `'connecting'`, `'connected'`, or `'error'`.
  final String connectionStatus;
  /// `'idle'`, `'moving'`, `'spraying'`, or `'error'`.
  final String robotStatus;
  /// Battery level from 0 to 100.
  final double batteryLevel;
  /// `'on'` or `'off'`.
  final String pumpState;
  final bool leftMotorActive;
  final bool rightMotorActive;
  final String lastInspectionLocation;
  /// Last prediction result from the API, if any.
  final PredictionResponse? lastPrediction;
  /// Last robot-generated disease event, if any.
  final DiseaseEvent? lastDiseaseEvent;
  /// ISO 8601 telemetry timestamp.
  final String timestamp;

  RobotTelemetry({
    required this.connectionStatus,
    required this.robotStatus,
    required this.batteryLevel,
    required this.pumpState,
    required this.leftMotorActive,
    required this.rightMotorActive,
    required this.lastInspectionLocation,
    this.lastPrediction,
    this.lastDiseaseEvent,
    required this.timestamp,
  });
}

/// Abstract interface for robot communication.
///
/// Implementations include [SimulatorRobotCommunication] (simulator) and
/// [RealRobotCommunication] (future physical hardware). Flutter UI depends
/// only on this interface, not on any specific implementation. All command
/// methods return [Future] and may throw typed communication errors. Stream
/// methods emit events asynchronously; Flutter subscribes and listens without
/// blocking.
abstract class RobotCommunicationInterface {
  /// Establish connection to the simulated or real ESP32.
  Future<void> connect();

  /// Terminate the connection.
  Future<void> disconnect();

  /// Check whether the connection is currently active.
  Future<bool> isConnected();

  /// Send a movement command to the robot.
  Future<CommandResponse> sendMovementCommand(MovementDirection direction);

  /// Request crop image capture.
  Future<ImageCaptureResult> requestCameraCapture();

  /// Request pump ON/OFF control.
  Future<PumpResponse> requestPumpControl(bool on);

  /// Subscribe to live telemetry updates.
  Stream<RobotTelemetry> subscribeToTelemetry();

  /// Subscribe to robot-generated disease events.
  Stream<DiseaseEvent> subscribeToDiseaseEvents();
}
