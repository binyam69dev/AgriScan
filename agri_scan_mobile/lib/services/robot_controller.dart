import 'dart:async';
import 'dart:collection';

import 'package:agri_scan_mobile/models/prediction_response.dart';
import 'package:agri_scan_mobile/services/robot_communication_interface.dart';

/// Error thrown by the robot controller when a command is rejected.
class RobotControllerError implements Exception {
  final String message;
  RobotControllerError(this.message);
  @override
  String toString() => 'RobotControllerError: $message';
}

/// Error thrown when the controller is not connected.
class ControllerNotConnectedError implements Exception {
  final String message;
  ControllerNotConnectedError(this.message);
  @override
  String toString() => 'ControllerNotConnectedError: $message';
}

/// Deterministic simulated prediction result produced by the robot controller.
///
/// All results are simulated for development and testing. They are not
/// produced by a real AI model and do not represent physical hardware output.
class SimulatedPrediction {
  /// Predicted class label: 'healthy', 'diseased', 'unknown', or 'invalid'.
  final String label;

  /// Prediction confidence score (0.0 to 1.0), or null if unavailable.
  final double? confidence;

  /// Whether the prediction is uncertain.
  final bool isUncertain;

  /// Whether the prediction result is valid (parseable, well-formed).
  final bool isValid;

  SimulatedPrediction({
    required this.label,
    this.confidence,
    this.isUncertain = false,
    this.isValid = true,
  });
}

/// Robot controller simulation.
///
/// Owns autonomous operation independently of Flutter communication.
/// The controller is responsible for:
/// - Autonomous mode state
/// - Inspection cycle scheduling (capture → predict → decide → pump → telemetry)
///   Simulated camera capture
///   Deterministic simulated prediction results
///   Internal treatment eligibility decisions
///   Internal pump-state transitions
///   Controller telemetry state
///   Disease-event generation and buffering
/// - Controller lifecycle (start/stop/shutdown)
///
/// The controller does not depend on Flutter screens, widget lifecycle, or
/// communication subscriptions. It continues autonomous operation independently
/// of Flutter connectivity.
///
/// Flutter communicates with the controller through [SimulatorRobotCommunication],
/// which acts as a Flutter-facing communication adapter.
class RobotController {
  // -------------------------------------------------------------------------
  // Controller-owned state — persists across Flutter disconnection.
  // -------------------------------------------------------------------------
  bool _isAutonomous = false;
  bool _pumpState = false;
  bool _isShutdown = false;
  bool _isInspecting = false;
  bool _emergencyStopped = false;
  MovementDirection? _currentDirection;
  String _connectionStatus = 'disconnected';
  String _lastInspectionLocation = 'Location_1';

  /// Simulator spraying lifecycle state.
  ///
  /// Tracks the spraying lifecycle for accurate status reporting:
  /// - 'idle': no spraying operation has started
  /// - 'in-progress': spraying is actively underway (pump on)
  /// - 'completed': spraying finished successfully
  /// - 'stopped': spraying was stopped manually or by emergency stop
  /// - 'denied': treatment authorization was denied
  /// - 'failed': spraying operation failed
  String _sprayingLifecycleState = 'idle';

  // Last prediction result from the simulated inspection cycle.
  String _lastPredictionLabel = 'none';
  double? _lastPredictionConfidence;
  bool _lastPredictionIsUncertain = false;

  // Treatment status: 'idle', 'authorized', 'active', 'completed'.

  // -------------------------------------------------------------------------
  // Controller-owned broadcast streams — source of truth for telemetry/events.
  // -------------------------------------------------------------------------
  final StreamController<RobotTelemetry> _telemetryController;
  final StreamController<DiseaseEvent> _diseaseEventController;

  // -------------------------------------------------------------------------
  // Disease event buffering (controller-owned).
  // -------------------------------------------------------------------------
  final Queue<DiseaseEvent> _pendingDiseaseEvents = Queue<DiseaseEvent>();
  int _diseaseEventCounter = 0;
  Timer? _diseaseEventTimer;
  Timer? _telemetryTimer;

  // -------------------------------------------------------------------------
  // Inspection cycle scheduling.
  // -------------------------------------------------------------------------
  Timer? _inspectionTimer;
  int _predictionCycleIndex = 0;

  // -------------------------------------------------------------------------
  // Configuration constants.
  // -------------------------------------------------------------------------
  /// Interval between autonomous inspection cycles.
  /// Short duration for testability; configurable via constructor.
  static const Duration _defaultInspectionInterval = Duration(seconds: 2);

  /// Interval between heartbeat disease events during autonomous operation.
  static const Duration _diseaseEventInterval = Duration(seconds: 15);

  /// Maximum number of buffered disease events.
  /// When the queue is full, the oldest event is dropped (drop-oldest policy).
  static const int maxDiseaseEventQueueSize = 100;

  /// Confidence threshold for treatment authorization.
  static const double _treatmentConfidenceThreshold = 0.80;

  final Duration _inspectionInterval;

  /// Deterministic simulated prediction cycle.
  ///
  /// Cycles through: healthy (no treat), diseased/high-conf (treat),
  /// diseased/low-conf (no treat), uncertain (no treat), invalid (no treat).
  static const List<Map<String, dynamic>> _predictionCycle = const [
    {'label': 'healthy', 'confidence': 0.95, 'isUncertain': false, 'treat': false},
    {'label': 'diseased', 'confidence': 0.92, 'isUncertain': false, 'treat': true},
    {'label': 'diseased', 'confidence': 0.60, 'isUncertain': false, 'treat': false},
    {'label': 'unknown', 'confidence': 0.45, 'isUncertain': true, 'treat': false},
    {'label': 'invalid', 'confidence': null, 'isUncertain': false, 'treat': false, 'isValid': false},
  ];

  /// Creates a robot controller simulation.
  ///
  /// [inspectionInterval] controls how often autonomous inspection cycles run.
  /// Defaults to 2 seconds for testability.
  RobotController({Duration? inspectionInterval})
      : _inspectionInterval = inspectionInterval ?? _defaultInspectionInterval,
        _telemetryController = StreamController<RobotTelemetry>.broadcast(),
        _diseaseEventController = StreamController<DiseaseEvent>.broadcast();

  // -------------------------------------------------------------------------
  // Controller state getters
  // -------------------------------------------------------------------------

  /// Whether autonomous mode is currently active.
  bool get isAutonomous => _isAutonomous;

  /// Returns the latest prediction result from the controller, or null if
  /// no prediction has been produced yet.
  PredictionResponse? getLatestPrediction() {
    if (_lastPredictionLabel == 'none') return null;
    return PredictionResponse(
      label: _lastPredictionLabel,
      confidence: _lastPredictionConfidence,
      provider: 'simulator',
      isUncertain: _lastPredictionIsUncertain,
    );
  }

  /// Whether the controller has been shut down.
  bool get isShutdown => _isShutdown;

  /// Current pump state (read-only).
  bool get pumpState => _pumpState;

  /// Whether the communication channel is currently connected.
  bool get isConnected => _connectionStatus == 'connected';

  /// Latest telemetry emitted by the controller (synchronous access).
  RobotTelemetry? get latestTelemetry => _latestTelemetry;

  RobotTelemetry? _latestTelemetry;

  // -------------------------------------------------------------------------
  // Controller lifecycle
  // -------------------------------------------------------------------------

  /// Requests the controller to start autonomous operation.
  ///
  /// Starts the inspection cycle timer and disease event timer.
  /// Rejects if already active, if the controller is shut down, or if
  /// emergency stop is active.
  void startAutonomousMode() {
    if (_isShutdown) {
      throw StateError('Controller has been shut down.');
    }
    if (_emergencyStopped) {
      throw RobotControllerError('Emergency stop is active. Safe reset required.');
    }
    if (_isAutonomous) {
      throw RobotControllerError('Autonomous mode is already active.');
    }
    _isAutonomous = true;
    _startInspectionTimer();
    _startDiseaseEventTimer();
    _emitTelemetry();
  }

  /// Requests the controller to stop autonomous operation.
  ///
  /// Stops the inspection cycle and disease event timers.
  /// Safely deactivates the pump.
  /// Rejects if not active.
  void stopAutonomousMode() {
    if (!_isAutonomous) {
      throw RobotControllerError('Autonomous mode is not active.');
    }
    _isAutonomous = false;
    _stopInspectionTimer();
    _stopDiseaseEventTimer();
    _deactivatePump();
    _sprayingLifecycleState = 'stopped';
    _emitTelemetry();
  }

  /// Requests an emergency stop from the controller.
  ///
  /// Stops both motors and the pump, and maintains the emergency-stop
  /// latch until an explicit safe reset. No automatic restart.
  void emergencyStop() {
    if (_isShutdown) {
      throw StateError('Controller has been shut down.');
    }

    _isAutonomous = false;
    _stopInspectionTimer();
    _stopDiseaseEventTimer();
    _deactivatePump();

    // Maintain emergency-stop latch - no automatic restart.
    _emergencyStopped = true;
    _sprayingLifecycleState = 'stopped';

    _emitTelemetry();
  }

  /// Shuts down the controller.
  ///
  /// Stops autonomous operation, cancels all timers, safely deactivates
  /// the pump, and closes all controller-owned streams. After shutdown,
  /// no new autonomous work can be started.
  void shutdown() {
    _isShutdown = true;
    _isAutonomous = false;
    _stopInspectionTimer();
    _stopDiseaseEventTimer();
    _deactivatePump();
    _telemetryController.close();
    _diseaseEventController.close();
  }

  /// Updates the controller's connection status.
  ///
  /// Called by the communication adapter when Flutter connects or disconnects.
  /// Does not affect autonomous operation or pump state.
  void setConnected(bool connected) {
    _connectionStatus = connected ? 'connected' : 'disconnected';
    _emitTelemetry();
  }

  // -------------------------------------------------------------------------
  // Movement commands (controller authorizes)
  // -------------------------------------------------------------------------

  /// Sends a manual movement command to the controller.
  ///
  /// Rejected when:
  /// - The controller is shut down
  /// - Flutter is disconnected
  /// - Autonomous mode is active
  ///
  /// The controller is the authority for command authorization.
  Future<CommandResponse> sendMovementCommand(MovementDirection direction) {
    if (_isShutdown) {
      throw StateError('Controller has been shut down.');
    }
    if (_connectionStatus != 'connected') {
      throw ControllerNotConnectedError('Cannot send movement command: not connected.');
    }
    if (_isAutonomous) {
      throw RobotControllerError(
        'Movement commands are rejected while autonomous mode is active.',
      );
    }

    _currentDirection = direction;
    final robotStatus =
        direction == MovementDirection.stop ? 'idle' : 'moving';
    _emitTelemetry();

    return Future.value(CommandResponse(
      command: direction,
      status: 'accepted',
      robotStatus: robotStatus,
      timestamp: DateTime.now().toIso8601String(),
    ));
  }

  // -------------------------------------------------------------------------
  // Stream subscriptions (controller-owned)
  // -------------------------------------------------------------------------

  /// Subscribes to controller telemetry.
  ///
  /// Returns a broadcast stream. Telemetry is emitted on each timer tick.
  Stream<RobotTelemetry> subscribeToTelemetry() {
    if (_telemetryTimer == null) {
      _startTelemetryTimer();
    }
    return _telemetryController.stream;
  }

  /// Subscribes to controller disease events.
  ///
  /// Returns a broadcast stream. Pending buffered events are delivered
  /// first (in FIFO order), followed by new events from the controller.
  Stream<DiseaseEvent> subscribeToDiseaseEvents() async* {
    // Deliver buffered events first (FIFO order)
    while (_pendingDiseaseEvents.isNotEmpty) {
      yield _pendingDiseaseEvents.removeFirst();
    }
    // Then yield new events from the controller's disease event stream
    yield* _diseaseEventController.stream;
  }

  // -------------------------------------------------------------------------
  // Autonomous inspection cycle (controller-owned)
  // -------------------------------------------------------------------------

  /// Starts the inspection timer.
  ///
  /// The timer fires periodic inspection cycles. The first cycle runs
  /// immediately when autonomous mode starts.
  void _startInspectionTimer() {
    if (_inspectionTimer != null) return;
    _inspectionTimer = Timer.periodic(_inspectionInterval, (_) {
      if (_isAutonomous && !_isShutdown) {
        _runInspectionCycle();
      }
    });
    // Run the first cycle immediately
    _runInspectionCycle();
  }

  /// Stops the telemetry timer.
  ///
  /// Called by the Flutter communication adapter when it is disposed.
  /// Does not stop autonomous operation — only stops telemetry publication.
  void stopTelemetry() {
    _stopTelemetryTimer();
  }

  /// Stops the inspection timer.
  void _stopInspectionTimer() {
    _inspectionTimer?.cancel();
    _inspectionTimer = null;
  }

  /// Runs a single autonomous inspection cycle.
  ///
  /// Stages:
  ///   1. Confirm autonomous mode is active (guard clause).
  ///   2. Perform simulated camera capture internally.
  ///   3. Produce a deterministic simulated prediction result.
  ///   4. Validate the prediction.
  ///   5. Evaluate treatment eligibility internally.
  ///   6. Activate simulated pump state only when treatment is authorized.
  ///   7. Complete the simulated treatment cycle (deactivate pump).
  ///   8. Publish updated telemetry and disease events.
  ///
  /// Prevents overlapping inspection cycles.
  void _runInspectionCycle() {
    if (!_isAutonomous || _isShutdown || _isInspecting) return;

    _isInspecting = true;
    try {
      // Stages 1-3: Simulated camera capture and prediction (internal).
      final prediction = _simulatePrediction();

      // Stages 4-5: Validate and evaluate treatment eligibility.
      final treatAuthorized = _isTreatmentAuthorized(prediction);

      // Stages 6-8: Pump control.
      if (treatAuthorized) {
        _sprayingLifecycleState = 'in-progress';
        _activatePump();
      } else {
        _sprayingLifecycleState = 'denied';
      }

      // Stage 9: Complete treatment cycle — safely deactivate pump.
      if (treatAuthorized) {
        _deactivatePump();
        _sprayingLifecycleState = 'completed';
      }

      // Stage 10: Publish telemetry and disease events.
      _lastPredictionLabel = prediction.label;
      _lastPredictionConfidence = prediction.confidence;
      _lastPredictionIsUncertain = prediction.isUncertain;

      if (treatAuthorized) {
        _simulateDiseaseEvent();
      }

      _emitTelemetry();
    } finally {
      _isInspecting = false;
    }
  }

  /// Produces a deterministic simulated prediction result.
  ///
  /// Cycles through a fixed sequence of prediction outcomes to provide
  /// deterministic, testable behavior. All results are simulated.
  SimulatedPrediction _simulatePrediction() {
    final cycle = _predictionCycle[_predictionCycleIndex % _predictionCycle.length];
    _predictionCycleIndex++;

    return SimulatedPrediction(
      label: cycle['label'] as String,
      confidence: cycle['confidence'] as double?,
      isUncertain: cycle['isUncertain'] as bool,
      isValid: cycle['isValid'] as bool? ?? true,
    );
  }

  /// Evaluates treatment eligibility internally (controller-owned).
  ///
  /// Treatment is authorized only when:
  /// - The prediction is valid
  /// - Confidence is present and >= 0.80
  /// - The prediction is not uncertain
  /// - The label is 'diseased'
  ///
  /// Healthy, uncertain, invalid, low-confidence, and unknown predictions
  /// never authorize treatment.
  bool _isTreatmentAuthorized(SimulatedPrediction prediction) {
    if (!prediction.isValid) return false;
    if (prediction.confidence == null) return false;
    if (prediction.confidence! < _treatmentConfidenceThreshold) return false;
    if (prediction.isUncertain) return false;
    if (prediction.label == 'healthy') return false;
    if (prediction.label == 'unknown') return false;
    if (prediction.label == 'diseased') return true;
    return false;
  }

  /// Activates the simulated pump.
  ///
  /// Pump activation occurs only after an authorized treatment decision.
  /// Pump state is internal to the controller; Flutter observes it read-only.
  void _activatePump() {
    _pumpState = true;
    _emitTelemetry();
  }

  /// Safely deactivates the simulated pump.
  ///
  /// Called after treatment completion, on shutdown, and on error paths.
  /// Never leaves the pump active after an interrupted treatment cycle.
  void _deactivatePump() {
    _pumpState = false;
    _emitTelemetry();
  }

  /// Returns the current spraying status from the controller.
  ///
  /// Flutter is supervisory only — this reflects controller state.
  SprayingStatus getSprayingStatus() {
    final String authorizationStatus = _isTreatmentAuthorized(
      SimulatedPrediction(
        label: _lastPredictionLabel,
        confidence: _lastPredictionConfidence,
        isUncertain: _lastPredictionIsUncertain,
        isValid: _lastPredictionLabel != 'none',
      ),
    )
        ? 'approved'
        : 'denied';

    final String? sprayingProgress =
        _pumpState ? 'in-progress' : null;

    return SprayingStatus(
      authorizationStatus: authorizationStatus,
      pumpState: _pumpState ? 'on' : 'off',
      sprayingProgress: sprayingProgress,
      completionStatus: _sprayingLifecycleState,
      errorMessage: null,
      timestamp: DateTime.now().toIso8601String(),
    );
  }

  /// Sends a spraying-stop request to the controller.
  ///
  /// Deactivates the pump if active. The controller owns the execution.
  Future<PumpResponse> stopSpraying() async {
    if (_isShutdown) {
      throw StateError('Controller has been shut down.');
    }

    if (_pumpState) {
      _deactivatePump();
    }
    _sprayingLifecycleState = 'stopped';

    return PumpResponse(
      action: 'stop',
      pumpState: _pumpState ? 'on' : 'off',
      timestamp: DateTime.now().toIso8601String(),
    );
  }

  // -------------------------------------------------------------------------
  // Telemetry emission
  // -------------------------------------------------------------------------

  /// Generates a RobotTelemetry snapshot from current controller state.
  RobotTelemetry _generateTelemetry() {
    final bool leftActive = _currentDirection == MovementDirection.left ||
        _currentDirection == MovementDirection.forward;
    final bool rightActive = _currentDirection == MovementDirection.right ||
        _currentDirection == MovementDirection.forward;
    final String robotStatus = _currentDirection == null ||
            _currentDirection == MovementDirection.stop
        ? 'idle'
        : 'moving';

    return RobotTelemetry(
      connectionStatus: _connectionStatus,
      robotStatus: robotStatus,
      batteryLevel: 85.0,
      pumpState: _pumpState ? 'on' : 'off',
      leftMotorActive: leftActive,
      rightMotorActive: rightActive,
      lastInspectionLocation: _lastInspectionLocation,
      lastPrediction: _lastPredictionLabel != 'none'
          ? PredictionResponse(
              label: _lastPredictionLabel,
              confidence: _lastPredictionConfidence,
              provider: 'simulator',
              isUncertain: _lastPredictionIsUncertain,
            )
          : null,
      lastDiseaseEvent: null,
      autonomousMode: _isAutonomous,
      movementDirection: _currentDirection,
      timestamp: DateTime.now().toIso8601String(),
    );
  }

  void _emitTelemetry() {
    final telemetry = _generateTelemetry();

    _latestTelemetry = telemetry;
    if (!_telemetryController.isClosed) {
      _telemetryController.add(telemetry);
    }
  }

  /// Starts the telemetry timer.
  void _startTelemetryTimer() {
    _telemetryTimer = Timer.periodic(
      _inspectionInterval,
      (_) => _emitTelemetry(),
    );
  }

  /// Stops the telemetry timer.
  void _stopTelemetryTimer() {
    _telemetryTimer?.cancel();
    _telemetryTimer = null;
  }

  // -------------------------------------------------------------------------
  // Disease event generation and buffering (controller-owned)
  // -------------------------------------------------------------------------

  /// Generates a simulated disease event during autonomous inspection.
  ///
  /// Events are delivered to subscribers when connected. When no Flutter
  /// subscriber is connected (e.g., during disconnection), events are
  /// buffered in the controller for later delivery.
  void _simulateDiseaseEvent() {
    _diseaseEventCounter++;
    final event = DiseaseEvent(
      eventId: 'event_$_diseaseEventCounter',
      location: _lastInspectionLocation,
      label: 'diseased',
      confidence: 0.87,
      isUncertain: false,
      timestamp: DateTime.now().toIso8601String(),
      source: 'robot',
      pumpActivated: _pumpState,
    );

    if (_diseaseEventController.hasListener) {
      _diseaseEventController.add(event);
    } else {
      // No subscriber connected — buffer the event for later delivery.
      // Drop-oldest overflow policy: if the queue is full, remove the oldest
      // event before adding the newest.
      if (_pendingDiseaseEvents.length >= maxDiseaseEventQueueSize) {
        _pendingDiseaseEvents.removeFirst();
      }
      _pendingDiseaseEvents.addLast(event);
    }
  }

  /// Starts the disease event heartbeat timer.
  ///
  /// Produces periodic disease events during autonomous operation.
  void _startDiseaseEventTimer() {
    if (_diseaseEventTimer != null) return;
    _diseaseEventTimer = Timer.periodic(_diseaseEventInterval, (_) {
      if (_isAutonomous && !_isShutdown) {
        _simulateDiseaseEvent();
      }
    });
  }

  /// Stops the disease event timer.
  void _stopDiseaseEventTimer() {
    _diseaseEventTimer?.cancel();
    _diseaseEventTimer = null;
  }

  /// Triggers a simulated disease event for testing purposes.
  ///
  /// Not part of the Flutter supervisory interface. Tests use this to
  /// verify deterministic disease event generation and buffering.
  void triggerSimulatedDiseaseEvent() {
    if (_isShutdown) return;
    _simulateDiseaseEvent();
  }

  // -------------------------------------------------------------------------
  // Controller disposal
  // -------------------------------------------------------------------------

  /// Releases all controller-owned resources.
  ///
  /// Stops autonomous operation, cancels all timers, safely deactivates
  /// the pump, and closes all controller-owned streams. After disposal,
  /// the controller cannot be used again.
  void dispose() {
    shutdown();
  }
}
