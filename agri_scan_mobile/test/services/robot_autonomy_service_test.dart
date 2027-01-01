import 'dart:async';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:agri_scan_mobile/services/robot_communication_interface.dart';
import 'package:agri_scan_mobile/services/api_service.dart';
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
  Stream<RobotTelemetry> subscribeToTelemetry() => Stream.empty();

  @override
  Stream<DiseaseEvent> subscribeToDiseaseEvents() => Stream.empty();

  @override
  void dispose() {}

  bool _isConnected = false;

  void setConnected(bool value) => _isConnected = value;
}

class MockApiService extends ApiService {
  final Future<ApiResult<PredictionResponse>> Function(File) handler;

  MockApiService({required this.handler}) : super();

  @override
  Future<ApiResult<PredictionResponse>> predictImage(File imageFile) async {
    return handler(imageFile);
  }
}

void main() {
  group('RobotAutonomyService', () {
    group('Initial state', () {
      test('Initial workflow state is idle', () {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
          apiService: MockApiService(
            handler: (file) async =>
                ApiSuccess(PredictionResponse(
                  label: 'healthy',
                  confidence: 0.9,
                  provider: 'keras',
                  isUncertain: false,
                )),
          ),
        );

        expect(service.currentState, WorkflowState.idle);
        expect(service.isRunning, isFalse);
      });
    });

    group('Simulator-internal capture', () {
      test('Returns error since Flutter does not request capture', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
          apiService: MockApiService(
            handler: (file) async =>
                ApiSuccess(PredictionResponse(
                  label: 'healthy',
                  confidence: 0.9,
                  provider: 'keras',
                  isUncertain: false,
                )),
          ),
        );

        final result = await service.runAutonomousInspection();

        expect(result.state, WorkflowState.error);
        expect(result.error, contains('simulator-internal'));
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
          apiService: MockApiService(
            handler: (file) async =>
                ApiSuccess(PredictionResponse(
                  label: 'healthy',
                  confidence: 0.9,
                  provider: 'keras',
                  isUncertain: false,
                )),
          ),
        );

        final result = await service.runAutonomousInspection();

        expect(result.state, WorkflowState.error);
        expect(result.error, contains('Robot not connected'));
        expect(result.treatmentAvailable, isFalse);
      });
    });

    group('Duplicate invocation', () {
      test('Is rejected', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
          apiService: MockApiService(
            handler: (file) async =>
                ApiSuccess(PredictionResponse(
                  label: 'healthy',
                  confidence: 0.9,
                  provider: 'keras',
                  isUncertain: false,
                )),
          ),
        );

        final future1 = service.runAutonomousInspection();
        final result2 = await service.runAutonomousInspection();

        expect(result2.state, WorkflowState.error);
        expect(result2.error, contains('Workflow already running'));

        final result1 = await future1;
        expect(result1.state, WorkflowState.error);
      });
    });

    group('Capabilities', () {
      test('Movement remains unavailable', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
          apiService: MockApiService(
            handler: (file) async =>
                ApiSuccess(PredictionResponse(
                  label: 'healthy',
                  confidence: 0.9,
                  provider: 'keras',
                  isUncertain: false,
                )),
          ),
        );

        final result = await service.runAutonomousInspection();

        expect(result.movementAvailable, isFalse);
      });

      test('Pump/treatment remains unavailable', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
          apiService: MockApiService(
            handler: (file) async =>
                ApiSuccess(PredictionResponse(
                  label: 'diseased',
                  confidence: 0.95,
                  provider: 'keras',
                  isUncertain: false,
                )),
          ),
        );

        final result = await service.runAutonomousInspection();

        expect(result.treatmentAvailable, isFalse);
        expect(result.decision, isNull);
      });
    });

    group('State after workflow', () {
      test('Returns to idle after error', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
          apiService: MockApiService(
            handler: (file) async =>
                ApiSuccess(PredictionResponse(
                  label: 'healthy',
                  confidence: 0.9,
                  provider: 'keras',
                  isUncertain: false,
                )),
          ),
        );

        await service.runAutonomousInspection();

        expect(service.currentState, WorkflowState.error);
        expect(service.isRunning, isFalse);
      });
    });
  });
}
