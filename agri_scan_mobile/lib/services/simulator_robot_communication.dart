import 'dart:async';

import 'package:agri_scan_mobile/services/robot_communication_interface.dart';
import 'package:agri_scan_mobile/services/robot_controller.dart';

/// Flutter-facing robot communication adapter.
///
/// Wraps a [RobotController] and exposes it through the
/// [RobotCommunicationInterface] contract. The adapter is responsible for
/// Flutter communication lifecycle only:
/// - connect() / disconnect() / isConnected()
/// - Forwarding supervisory commands to the controller
/// - Exposing telemetry and disease-event streams
///
/// The adapter does NOT own autonomous operation. The controller continues
/// autonomous inspection independently of Flutter connectivity and
/// communication-adapter disposal.
///
/// Adapter disposal closes adapter-owned resources but does NOT stop the
/// controller. Controller shutdown is a separate, explicit lifecycle
/// operation performed on the controller itself.
class SimulatorRobotCommunication implements RobotCommunicationInterface {
  /// The controller this adapter communicates with.
  ///
  /// Owned externally (e.g., by the app shell). The adapter does not
  /// create or destroy the controller.
  final RobotController _controller;

  /// Whether this adapter has been disposed.
  ///
  /// After disposal, all adapter methods throw [StateError].
  bool _isDisposed = false;

  /// Creates a communication adapter for the given controller.
  ///
  /// The controller must already exist; the adapter does not create it.
  /// This allows the controller to outlive any single adapter instance,
  /// supporting reconnection through a new adapter.
  SimulatorRobotCommunication({required RobotController controller})
      : _controller = controller;

  // -------------------------------------------------------------------------
  // Communication lifecycle (adapter-owned)
  // -------------------------------------------------------------------------

  @override
  Future<void> connect() async {
    if (_isDisposed) {
      throw StateError('Communication adapter has been disposed.');
    }
    _controller.setConnected(true);
  }

  @override
  Future<void> disconnect() async {
    if (_isDisposed) {
      throw StateError('Communication adapter has been disposed.');
    }
    // Detach Flutter communication channel. The controller keeps running
    // autonomously; disconnect() does not stop autonomous operation.
    _controller.setConnected(false);
  }

  @override
  Future<bool> isConnected() async => _controller.isConnected;

  // -------------------------------------------------------------------------
  // Supervisory commands (delegated to controller)
  // -------------------------------------------------------------------------

  @override
  Future<void> startAutonomousMode() async {
    if (_isDisposed) {
      throw StateError('Communication adapter has been disposed.');
    }
    _controller.startAutonomousMode();
  }

  @override
  Future<void> stopAutonomousMode() async {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }
    _controller.stopAutonomousMode();
  }

  /// Request an emergency stop from the controller.
  ///
  /// Delegates to the controller's emergency stop handling.
  @override
  Future<void> emergencyStop() async {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }
    _controller.emergencyStop();
  }

  @override
  Future<InspectionResult> requestInspection() async {
    if (_isDisposed) {
      throw StateError('Communication adapter has been disposed.');
    }

    // Simulator-based inspection: delegate to the controller's internal
    // autonomous inspection cycle. Returns a simulated inspection result.
    final prediction = _controller.getLatestPrediction();
    return InspectionResult(
      accepted: true,
      inspectionId: 1,
      state: 'completed',
      message: 'Simulated inspection completed',
    );
  }

  @override
  Future<InspectionStatus> getInspectionStatus() async {
    if (_isDisposed) {
      throw StateError('Communication adapter has been disposed.');
    }

    final prediction = _controller.getLatestPrediction();
    return InspectionStatus(
      inspectionId: 1,
      state: 'completed',
      active: false,
      prediction: prediction,
    );
  }

  @override
  Future<SprayingStatus> getSprayingStatus() async {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }
    return _controller.getSprayingStatus();
  }

  @override
  Future<PumpResponse> stopSpraying() async {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }
    return _controller.stopSpraying();
  }

  @override
  Future<CommandResponse> sendMovementCommand(MovementDirection direction) {
    if (_isDisposed) {
      throw StateError('Communication adapter has been disposed.');
    }
    return _controller.sendMovementCommand(direction);
  }

  // -------------------------------------------------------------------------
  // Stream subscriptions (delegated to controller)
  // -------------------------------------------------------------------------

  @override
  Stream<RobotTelemetry> subscribeToTelemetry() {
    if (_isDisposed) {
      throw StateError('Communication adapter has been disposed.');
    }
    return _controller.subscribeToTelemetry();
  }

  @override
  Stream<DiseaseEvent> subscribeToDiseaseEvents() {
    if (_isDisposed) {
      throw StateError('Communication adapter has been disposed.');
    }
    return _controller.subscribeToDiseaseEvents();
  }

  // -------------------------------------------------------------------------
  // Adapter disposal
  // -------------------------------------------------------------------------

  /// Releases adapter-owned communication resources.
  ///
  /// Closes adapter state and marks the adapter as disposed. Stops the
  /// controller's telemetry timer but does NOT stop autonomous operation.
  /// Controller shutdown is a separate operation performed on the
  /// controller itself.
  @override
  void dispose() {
    _isDisposed = true;
    _controller.stopTelemetry();
  }
}
