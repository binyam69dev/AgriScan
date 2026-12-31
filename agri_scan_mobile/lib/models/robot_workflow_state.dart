import 'package:agri_scan_mobile/models/prediction_response.dart';
import 'package:agri_scan_mobile/services/robot_communication_interface.dart';

/// Workflow state for autonomous inspection.
enum WorkflowState {
  idle,
  connecting,
  capturing,
  predicting,
  deciding,
  completed,
  error,
  cancelled,
}

/// Decision made by the autonomous workflow coordinator.
class WorkflowDecision {
  /// Decision type: 'healthy', 'disease', 'uncertain', 'low_confidence',
  /// 'mock_provider', 'unknown_label'.
  final String type;

  /// Human-readable reason for the decision.
  final String reason;

  /// Whether treatment was allowed (always false in S5).
  final bool treatmentAllowed;

  WorkflowDecision({
    required this.type,
    required this.reason,
    required this.treatmentAllowed,
  });
}

/// Result of an autonomous inspection workflow.
class WorkflowResult {
  final WorkflowState state;
  final PredictionResponse? prediction;
  final ImageCaptureResult? captureResult;
  final WorkflowDecision? decision;
  final bool movementAvailable;
  final bool treatmentAvailable;
  final String? error;
  final DateTime timestamp;

  WorkflowResult({
    required this.state,
    this.prediction,
    this.captureResult,
    this.decision,
    this.movementAvailable = false,
    this.treatmentAvailable = false,
    this.error,
    required this.timestamp,
  });
}
