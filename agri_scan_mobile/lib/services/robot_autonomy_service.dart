import 'dart:async';

import 'package:agri_scan_mobile/models/prediction_response.dart';
import 'package:agri_scan_mobile/models/robot_workflow_state.dart';
import 'package:agri_scan_mobile/services/robot_communication_interface.dart';

/// Autonomous workflow coordinator for S5.
///
/// Coordinates a single-cycle inspection:
///   connect → capture → predict → decide → return result.
///
/// Movement control and pump/treatment control are not available in S5
/// (deferred to S6/S7). The service depends only on
/// [RobotCommunicationInterface], not on any concrete
/// simulator implementation.
class RobotAutonomyService {
  final RobotCommunicationInterface _robotCommunication;

  WorkflowState _state = WorkflowState.idle;
  WorkflowResult? _result;
  bool _isRunning = false;
  bool _cancelled = false;

  /// Current workflow state.
  WorkflowState get currentState => _state;

  /// Whether a workflow is currently running.
  bool get isRunning => _isRunning;

  RobotAutonomyService({
    required this._robotCommunication,
  });

  /// Run a single autonomous inspection cycle.
  ///
  /// Sequence:
  ///   1. Validate robot connection.
  ///   2. Request inspection via [RobotCommunicationInterface.requestInspection].
  ///   3. Poll inspection status via [RobotCommunicationInterface.getInspectionStatus].
  ///   4. Apply autonomous decision policy to the prediction result.
  ///   5. Return [WorkflowResult] with final outcome.
  ///
  /// Rejects duplicate concurrent calls. Cancellable via [cancelInspection].
  /// Movement and treatment capabilities remain unavailable in S5.
  Future<WorkflowResult> runAutonomousInspection() async {
    if (_isRunning) {
      return _result ??
          WorkflowResult(
            state: WorkflowState.error,
            error: 'Workflow already running',
            movementAvailable: false,
            treatmentAvailable: false,
            timestamp: DateTime.now(),
          );
    }

    _isRunning = true;
    _cancelled = false;
    _state = WorkflowState.connecting;

    try {
      // Step 1: Check robot connection.
      if (!(await _robotCommunication.isConnected())) {
        return WorkflowResult(
          state: WorkflowState.error,
          error: 'Robot not connected',
          movementAvailable: false,
          treatmentAvailable: false,
          timestamp: DateTime.now(),
        );
      }

      // Step 2: Request inspection from the controller.
      _state = WorkflowState.capturing;
      if (_cancelled) {
        return _cancelledResult();
      }

      final inspectionResult = await _robotCommunication.requestInspection();
      if (!_cancelled) {
        _state = WorkflowState.predicting;
      }
      if (_cancelled) {
        return _cancelledResult();
      }

      if (!inspectionResult.accepted) {
        return WorkflowResult(
          state: WorkflowState.error,
          error: inspectionResult.message,
          movementAvailable: false,
          treatmentAvailable: false,
          timestamp: DateTime.now(),
        );
      }

      // Step 3: Get inspection status and prediction result.
      final status = await _robotCommunication.getInspectionStatus();
      if (_cancelled) {
        return _cancelledResult();
      }

      final prediction = status.prediction;
      if (prediction == null) {
        return WorkflowResult(
          state: WorkflowState.error,
          error: 'Inspection completed but no prediction result available',
          movementAvailable: false,
          treatmentAvailable: false,
          timestamp: DateTime.now(),
        );
      }

      // Step 4: Apply autonomous decision policy.
      final decision = _makeDecision(prediction);
      _state = WorkflowState.completed;

      return WorkflowResult(
        state: WorkflowState.completed,
        prediction: prediction,
        decision: decision,
        movementAvailable: false,
        treatmentAvailable: false,
        inspectionId: inspectionResult.inspectionId,
        timestamp: DateTime.now(),
      );
    } on Exception catch (e) {
      return WorkflowResult(
        state: WorkflowState.error,
        error: e.toString(),
        movementAvailable: false,
        treatmentAvailable: false,
        timestamp: DateTime.now(),
      );
    } finally {
      _isRunning = false;
      _cancelled = false;
    }
  }

  /// Cancel the current workflow inspection.
  ///
  /// After cancellation, the next [runAutonomousInspection] call will
  /// return a cancelled result.
  Future<void> cancelInspection() async {
    _cancelled = true;
  }

  WorkflowResult _cancelledResult({
    PredictionResponse? prediction,
    ImageCaptureResult? captureResult,
  }) {
    return WorkflowResult(
      state: WorkflowState.cancelled,
      prediction: prediction,
      captureResult: captureResult,
      decision: WorkflowDecision(
        type: 'cancelled',
        reason: 'Workflow cancelled by user',
        treatmentAllowed: false,
      ),
      movementAvailable: false,
      treatmentAvailable: false,
      timestamp: DateTime.now(),
    );
  }

  /// Apply the autonomous decision policy to a prediction result.
  ///
  /// S5 policy:
  ///   - Mock provider → no treatment (not trusted).
  ///   - Uncertain prediction → no treatment.
  ///   - Confidence < 0.80 → no treatment.
  ///   * Healthy → no treatment.
  ///   - Diseased (keras, confident) → disease detected; treatment unavailable in S5.
  WorkflowDecision _makeDecision(PredictionResponse prediction) {
    // Mock provider rejected for autonomous treatment.
    if (prediction.provider == 'mock') {
      return WorkflowDecision(
        type: 'mock_provider',
        reason:
            'Mock provider predictions are not trusted for autonomous treatment',
        treatmentAllowed: false,
      );
    }

    // Uncertain predictions - no treatment.
    if (prediction.isUncertain == true) {
      return WorkflowDecision(
        type: 'uncertain',
        reason: 'Prediction is uncertain; no autonomous treatment',
        treatmentAllowed: false,
      );
    }

    // Confidence below threshold - no treatment.
    if ((prediction.confidence ?? 0.0) < 0.80) {
      return WorkflowDecision(
        type: 'low_confidence',
        reason: 'Confidence below treatment threshold (0.80); no autonomous treatment',
        treatmentAllowed: false,
      );
    }

    // Healthy prediction - no treatment.
    if (prediction.label == 'healthy') {
      return WorkflowDecision(
        type: 'healthy',
        reason: 'Healthy prediction; no treatment needed',
        treatmentAllowed: false,
      );
    }

    // Disease prediction - treatment unavailable in S5.
    if (prediction.label == 'diseased' && prediction.provider == 'keras') {
      return WorkflowDecision(
        type: 'disease',
        reason: 'Disease detected; treatment unavailable in S5',
        treatmentAllowed: false,
      );
    }

    // Unknown label - no treatment.
    return WorkflowDecision(
      type: 'unknown_label',
      reason:
          'Unknown prediction label: ${prediction.label}; no autonomous treatment',
      treatmentAllowed: false,
    );
  }
}
