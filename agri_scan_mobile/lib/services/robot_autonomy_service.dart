import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:agri_scan_mobile/models/prediction_response.dart';
import 'package:agri_scan_mobile/services/api_service.dart';
import 'package:agri_scan_mobile/models/robot_workflow_state.dart';
import 'package:agri_scan_mobile/services/robot_communication_interface.dart';

/// Autonomous workflow coordinator for S5.
///
/// Coordinates a single-cycle inspection:
///   connect → capture → predict → decide → return result.
///
/// Movement control and pump/treatment control are not available in S5
/// (deferred to S6/S7). The service depends only on
/// [RobotCommunicationInterface] and [ApiService], not on any concrete
/// simulator implementation.
class RobotAutonomyService {
  final RobotCommunicationInterface _robotCommunication;
  final ApiService _apiService;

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
    required this._apiService,
  });

  /// Run a single autonomous inspection cycle.
  ///
  /// Sequence:
  ///   1. Validate robot connection.
  ///   2. Request camera capture via [RobotCommunicationInterface].
  ///   3. Decode image data and write to a temporary file.
  ///   4. Submit image to [ApiService.predictImage].
  ///   5. Apply autonomous decision policy.
  ///   6. Return [WorkflowResult] with final outcome.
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

    File? tempFile;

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

      _state = WorkflowState.capturing;
      if (_cancelled) {
        return _cancelledResult();
      }

      // Step 2: Request camera capture.
      final captureResult = await _robotCommunication.requestCameraCapture();
      if (captureResult.imageData.isEmpty) {
        return WorkflowResult(
          state: WorkflowState.error,
          captureResult: captureResult,
          error: 'Image capture failed: empty image data',
          movementAvailable: false,
          treatmentAvailable: false,
          timestamp: DateTime.now(),
        );
      }

      _state = WorkflowState.predicting;
      if (_cancelled) {
        return _cancelledResult(captureResult: captureResult);
      }

      // Step 3: Decode image data and write to temporary file.
      final bytes = base64Decode(captureResult.imageData);
      tempFile = File(
        '${Directory.systemTemp.path}/agri_scan_autonomous_${DateTime.now().millisecondsSinceEpoch}.png',
      );
      await tempFile.writeAsBytes(bytes);

      // Step 4: Submit image to prediction API.
      final apiResult = await _apiService.predictImage(tempFile);
      if (apiResult is ApiFailure<PredictionResponse>) {
        return WorkflowResult(
          state: WorkflowState.error,
          captureResult: captureResult,
          error: apiResult.message,
          movementAvailable: false,
          treatmentAvailable: false,
          timestamp: DateTime.now(),
        );
      }

      final prediction = (apiResult as ApiSuccess<PredictionResponse>).data;

      _state = WorkflowState.deciding;
      if (_cancelled) {
        return _cancelledResult(
          captureResult: captureResult,
          prediction: prediction,
        );
      }

      // Step 5: Apply autonomous decision policy.
      final decision = _makeDecision(prediction);

      _state = WorkflowState.completed;
      return WorkflowResult(
        state: WorkflowState.completed,
        prediction: prediction,
        captureResult: captureResult,
        decision: decision,
        movementAvailable: false,
        treatmentAvailable: false,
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
      if (tempFile != null) {
        try {
          await tempFile.delete();
        } catch (_) {
          // Cleanup failure must not mask the original result.
        }
      }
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
