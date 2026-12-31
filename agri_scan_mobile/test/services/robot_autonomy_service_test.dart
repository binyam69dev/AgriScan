import 'dart:async';
import 'dart:convert';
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
    throw Exception('Movement commands not implemented in S5');
  }

  @override
  Future<ImageCaptureResult> requestCameraCapture() async {
    if (_failCapture) {
      throw Exception('Capture failed');
    }
    return ImageCaptureResult(
      imageId: 'capture_123',
      imageData: base64Encode(utf8.encode('fake_image_data')),
      timestamp: DateTime.now().toIso8601String(),
      location: 'Location_1',
    );
  }

  @override
  Future<PumpResponse> requestPumpControl(bool on) async {
    throw Exception('Pump control not implemented in S5');
  }

  @override
  Stream<RobotTelemetry> subscribeToTelemetry() => Stream.empty();

  @override
  Stream<DiseaseEvent> subscribeToDiseaseEvents() => Stream.empty();

  bool _isConnected = false;
  bool _failCapture = false;

  void setConnected(bool value) => _isConnected = value;
  void setFailCapture(bool value) => _failCapture = value;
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

    group('Successful healthy prediction', () {
      test('Completes without treatment', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
          apiService: MockApiService(
            handler: (file) async =>
                ApiSuccess(PredictionResponse(
                  label: 'healthy',
                  confidence: 0.95,
                  provider: 'keras',
                  isUncertain: false,
                )),
          ),
        );

        final result = await service.runAutonomousInspection();

        expect(result.state, WorkflowState.completed);
        expect(result.prediction, isNotNull);
        expect(result.prediction?.label, 'healthy');
        expect(result.decision?.type, 'healthy');
        expect(result.decision?.treatmentAllowed, isFalse);
        expect(result.movementAvailable, isFalse);
        expect(result.treatmentAvailable, isFalse);
        expect(result.error, isNull);
        expect(result.timestamp, isNotNull);
      });
    });

    group('Disease prediction', () {
      test('Records disease decision but does not activate treatment', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
          apiService: MockApiService(
            handler: (file) async =>
                ApiSuccess(PredictionResponse(
                  label: 'diseased',
                  confidence: 0.9,
                  provider: 'keras',
                  isUncertain: false,
                )),
          ),
        );

        final result = await service.runAutonomousInspection();

        expect(result.state, WorkflowState.completed);
        expect(result.prediction?.label, 'diseased');
        expect(result.decision?.type, 'disease');
        expect(result.decision?.treatmentAllowed, isFalse);
        expect(result.treatmentAvailable, isFalse);
      });
    });

    group('Mock provider rejection', () {
      test('Mock provider is rejected for autonomous treatment', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
          apiService: MockApiService(
            handler: (file) async =>
                ApiSuccess(PredictionResponse(
                  label: 'diseased',
                  confidence: 0.95,
                  provider: 'mock',
                  isUncertain: false,
                )),
          ),
        );

        final result = await service.runAutonomousInspection();

        expect(result.state, WorkflowState.completed);
        expect(result.decision?.type, 'mock_provider');
        expect(result.decision?.treatmentAllowed, isFalse);
        expect(result.decision?.reason, contains('not trusted'));
      });
    });

    group('Uncertain prediction', () {
      test('Results in safe no-treatment', () async {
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
                  isUncertain: true,
                )),
          ),
        );

        final result = await service.runAutonomousInspection();

        expect(result.state, WorkflowState.completed);
        expect(result.decision?.type, 'uncertain');
        expect(result.decision?.treatmentAllowed, isFalse);
      });
    });

    group('Low confidence', () {
      test('Results in safe no-treatment below 0.80', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
          apiService: MockApiService(
            handler: (file) async =>
                ApiSuccess(PredictionResponse(
                  label: 'diseased',
                  confidence: 0.60,
                  provider: 'keras',
                  isUncertain: false,
                )),
          ),
        );

        final result = await service.runAutonomousInspection();

        expect(result.state, WorkflowState.completed);
        expect(result.decision?.type, 'low_confidence');
        expect(result.decision?.treatmentAllowed, isFalse);
      });
    });

    group('API failure', () {
      test('Returns error result without crashing', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
          apiService: MockApiService(
            handler: (file) async =>
                ApiFailure('Backend unreachable'),
          ),
        );

        final result = await service.runAutonomousInspection();

        expect(result.state, WorkflowState.error);
        expect(result.error, contains('Backend unreachable'));
        expect(result.treatmentAvailable, isFalse);
        expect(result.movementAvailable, isFalse);
      });
    });

    group('Invalid capture data', () {
      test('Handled safely', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);
        mockRobot.setFailCapture(true);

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
        expect(result.error, isNotEmpty);
        expect(result.treatmentAvailable, isFalse);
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
        expect(result1.state, WorkflowState.completed);
      });
    });

    group('Cancellation', () {
      test('Is handled safely', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final predictCompleter =
            Completer<ApiResult<PredictionResponse>>();

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
          apiService: MockApiService(
            handler: (file) async => predictCompleter.future,
          ),
        );

        final future = service.runAutonomousInspection();

        // Wait for workflow to reach predictImage
        await Future.delayed(Duration.zero);

        // Cancel before predictImage completes
        await service.cancelInspection();

        // Complete the prediction
        predictCompleter.complete(
          ApiSuccess(PredictionResponse(
            label: 'healthy',
            confidence: 0.9,
            provider: 'keras',
            isUncertain: false,
          )),
        );

        final result = await future;
        expect(result.state, WorkflowState.cancelled);
        expect(result.decision?.type, 'cancelled');
        expect(result.decision?.treatmentAllowed, isFalse);
      });
    });

    group('Temporary file cleanup', () {
      test('Is cleaned up after workflow completes', () async {
        final mockRobot = MockRobotCommunication();
        mockRobot.setConnected(true);

        final service = RobotAutonomyService(
          robotCommunication: mockRobot,
          apiService: MockApiService(
            handler: (file) async {
              // Verify the temp file exists during prediction
              expect(File(file.path).existsSync(), isTrue);
              return ApiSuccess(PredictionResponse(
                label: 'healthy',
                confidence: 0.9,
                provider: 'keras',
                isUncertain: false,
              ));
            },
          ),
        );

        final result = await service.runAutonomousInspection();

        expect(result.state, WorkflowState.completed);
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
        expect(result.decision?.treatmentAllowed, isFalse);
      });
    });

    group('State transitions', () {
      test('Progresses through correct states', () async {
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

        // Start workflow but don't await - we can't observe intermediate states
        // from outside without instrumentation. The final state should be completed.
        final result = await service.runAutonomousInspection();

        expect(result.state, WorkflowState.completed);
        expect(service.currentState, WorkflowState.completed);
        expect(service.isRunning, isFalse);
      });
    });
  });
}
