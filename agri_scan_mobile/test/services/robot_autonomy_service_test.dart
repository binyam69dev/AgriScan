import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:agri_scan_mobile/services/robot_communication_interface.dart';
import 'package:agri_scan_mobile/services/robot_autonomy_service.dart';
import 'package:agri_scan_mobile/models/robot_workflow_state.dart';
import 'package:agri_scan_mobile/models/prediction_response.dart';

class MockRobotCommunication implements RobotCommunicationInterface {
  @override
  Future<void> connect() async {
    _isConnected = true;
  }

  @override
  Future<void> disconnect() async {
    _isConnected = false;
  }

  @override
  Future<bool> isConnected() async => _isConnected;

  @override
  Future<CommandResponse> sendMovementCommand(MovementDirection direction) async {
    throw Exception('Movement commands not implemented in Phase 5');
  }

  @override
  Future<void> startAutonomousMode() async {}

  @override
  Future<void> stopAutonomousMode() async {}

  @override
  Future<void> emergencyStop() async {}

  @override
  Stream<RobotTelemetry> subscribeToTelemetry() => Stream.empty();

  @override
  Stream<DiseaseEvent> subscribeToDiseaseEvents() => Stream.empty();

  @override
  void dispose() {}

  @override
  Future<InspectionResult> requestInspection() async {
    return InspectionResult(
      accepted: true,
      inspectionId: 1,
      state: 'completed',
      message: 'Simulated inspection completed',
    );
  }

  @override
  Future<InspectionStatus> getInspectionStatus() async {
    return InspectionStatus(
      inspectionId: 1,
      state: 'completed',
      active: false,
      prediction: PredictionResponse(
        label: 'healthy',
        confidence: 0.9,
        provider: 'simulator',
        isUncertain: false,
      ),
    );
  }

  @override
  Future<SprayingStatus> getSprayingStatus() async {
    return SprayingStatus(
      authorizationStatus: 'denied',
      pumpState: 'off',
      sprayingProgress: null,
      completionStatus: 'completed',
      errorMessage: null,
      timestamp: DateTime.now().toIso8601String(),
    );
  }

  @override
  Future<PumpResponse> stopSpraying() async {
    return PumpResponse(
      action: 'stop',
      pumpState: 'off',
      timestamp: DateTime.now().toIso8601String(),
    );
  }

  bool _isConnected = false;

  void setConnected(bool value) => _isConnected = value;
}

void main() {
  group('RobotAutonomyService', () {
    group('Initial state', () {
      test('Initial workflow state is idle', () {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
        );

        expect(service.currentState, WorkflowState.idle);
        expect(service.isRunning, isFalse);
      });
    });

    group('Inspection workflow', () {
      test('Successful inspection returns prediction result', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
        );

        final result = await service.runAutonomousInspection();

        expect(result.state, WorkflowState.completed);
        expect(result.prediction, isNotNull);
        expect(result.prediction!.label, 'healthy');
        expect(result.treatmentAvailable, isFalse);
        expect(result.movementAvailable, isFalse);
        expect(result.timestamp, isNotNull);
      });
    });

    group('Connection failure', () {
      test('Prevents workflow execution', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(false);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
        );

        final result = await service.runAutonomousInspection();

        expect(result.state, WorkflowState.error);
        expect(result.error, contains('Robot not connected'));
        expect(result.treatmentAvailable, isFalse);
      });
    });

    group('Duplicate invocation', () {
      test('Is rejected while inspection is in progress', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
        );

        final future1 = service.runAutonomousInspection();
        final result2 = await service.runAutonomousInspection();

        expect(result2.state, WorkflowState.error);
        expect(result2.error, contains('Workflow already running'));

        final result1 = await future1;
        expect(result1.state, WorkflowState.completed);
      });
    });

    group('Capabilities', () {
      test('Movement remains unavailable', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
        );

        final result = await service.runAutonomousInspection();

        expect(result.movementAvailable, isFalse);
      });

      test('Pump/treatment remains unavailable', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
        );

        final result = await service.runAutonomousInspection();

        expect(result.treatmentAvailable, isFalse);
        expect(result.decision, isNotNull);
        expect(result.decision!.treatmentAllowed, isFalse);
      });
    });

    group('State after workflow', () {
      test('Returns to completed after successful inspection', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
        );

        await service.runAutonomousInspection();

        expect(service.currentState, WorkflowState.completed);
        expect(service.isRunning, isFalse);
      });
    });
  });
}