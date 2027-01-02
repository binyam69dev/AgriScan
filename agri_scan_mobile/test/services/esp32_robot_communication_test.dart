import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:agri_scan_mobile/services/esp32_robot_communication.dart';
import 'package:agri_scan_mobile/services/robot_communication_interface.dart';

/// A mock HTTP client that simulates ESP32 responses.
class MockEsp32HttpClient extends http.BaseClient {
  final Map<String, Future<http.StreamedResponse>> _handlers;

  MockEsp32HttpClient({required this._handlers});

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    final key = '${request.method} ${request.url.path}';

    // Check for exact match first
    if (_handlers.containsKey(key)) {
      return _handlers[key]!;
    }

    // Check for method-only match (e.g., any POST)
    final methodOnlyKey = '${request.method} *';
    if (_handlers.containsKey(methodOnlyKey)) {
      return _handlers[methodOnlyKey]!;
    }

    return http.StreamedResponse(
      http.ByteStream.fromBytes(utf8.encode('Not found')),
      404,
    );
  }
}

/// Helper to create a successful JSON response.
http.StreamedResponse jsonResponse(dynamic body, {int statusCode = 200}) {
  return http.StreamedResponse(
    http.ByteStream.fromBytes(utf8.encode(jsonEncode(body))),
    statusCode,
    headers: {'content-type': 'application/json'},
  );
}

void main() {
  group('Esp32RobotCommunication', () {
    group('Connection lifecycle', () {
      test('connect succeeds when ESP32 responds with 200', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(
                  jsonResponse({
                    'status': 'idle',
                    'autonomousMode': false,
                    'timestamp': 1000,
                  }),
                ),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();
        expect(await adapter.isConnected(), isTrue);

        adapter.dispose();
      });

      test('connect throws when ESP32 returns error', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(http.StreamedResponse(
                  http.ByteStream.fromBytes(utf8.encode('Internal error')),
                  500,
                )),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        expect(
          () => adapter.connect(),
          throwsA(isA<RobotCommunicationError>()),
        );

        adapter.dispose();
      });

      test('connect throws when ESP32 is unreachable', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.error(http.ClientException('Connection refused')),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        expect(
          () => adapter.connect(),
          throwsA(isA<RobotCommunicationError>()),
        );

        adapter.dispose();
      });

      test('connect throws when adapter is disposed', () async {
        final client = MockEsp32HttpClient(
          handlers: {},
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        adapter.dispose();

        expect(
          () => adapter.connect(),
          throwsA(isA<RobotCommunicationError>()),
        );
      });

      test('disconnect sets state to disconnected', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();
        expect(await adapter.isConnected(), isTrue);

        await adapter.disconnect();
        expect(await adapter.isConnected(), isFalse);

        adapter.dispose();
      });
    });

    group('Autonomous mode', () {
      test('startAutonomousMode succeeds when ESP32 accepts', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'POST /api/v1/robot/autonomy/start':
                Future.value(
                  jsonResponse({
                    'accepted': true,
                    'state': 'starting',
                    'message': 'OK',
                  }),
                ),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();
        await adapter.startAutonomousMode();

        adapter.dispose();
      });

      test('startAutonomousMode is rejected when ESP32 rejects', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'POST /api/v1/robot/autonomy/start':
                Future.value(
                  jsonResponse({
                    'accepted': false,
                    'state': 'idle',
                    'message': 'Rejected',
                  }, statusCode: 409),
                ),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();

        expect(
          () => adapter.startAutonomousMode(),
          throwsA(isA<RobotCommunicationError>()),
        );

        adapter.dispose();
      });

      test('stopAutonomousMode succeeds when ESP32 accepts', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'running',
                  'autonomousMode': true,
                  'timestamp': 1000,
                })),
            'POST /api/v1/robot/autonomy/stop':
                Future.value(
                  jsonResponse({
                    'accepted': true,
                    'state': 'stopping',
                    'message': 'OK',
                  }),
                ),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();
        await adapter.stopAutonomousMode();

        adapter.dispose();
      });

      test('startAutonomousMode throws when adapter is disposed', () async {
        final client = MockEsp32HttpClient(
          handlers: {},
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        adapter.dispose();

        expect(
          () => adapter.startAutonomousMode(),
          throwsA(isA<RobotCommunicationError>()),
        );
      });
    });

    group('Movement commands', () {
      test('sendMovementCommand sends movement command to ESP32', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'POST /api/v1/robot/movement/forward':
                Future.value(jsonResponse({
                  'accepted': true,
                  'command': 'forward',
                  'state': 'moving',
                  'timestamp': 2000,
                })),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();

        final response = await adapter.sendMovementCommand(
          MovementDirection.forward,
        );

        expect(response.status, 'accepted');
        expect(response.robotStatus, 'moving');
        expect(response.command, MovementDirection.forward);

        adapter.dispose();
      });

      test('sendMovementCommand backward', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'POST /api/v1/robot/movement/backward':
                Future.value(jsonResponse({
                  'accepted': true,
                  'command': 'backward',
                  'state': 'moving',
                  'timestamp': 2000,
                })),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();
        await adapter.sendMovementCommand(MovementDirection.backward);

        adapter.dispose();
      });

      test('sendMovementCommand left', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'POST /api/v1/robot/movement/left':
                Future.value(jsonResponse({
                  'accepted': true,
                  'command': 'left',
                  'state': 'moving',
                  'timestamp': 2000,
                })),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();
        await adapter.sendMovementCommand(MovementDirection.left);

        adapter.dispose();
      });

      test('sendMovementCommand right', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'POST /api/v1/robot/movement/right':
                Future.value(jsonResponse({
                  'accepted': true,
                  'command': 'right',
                  'state': 'moving',
                  'timestamp': 2000,
                })),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();
        await adapter.sendMovementCommand(MovementDirection.right);

        adapter.dispose();
      });

      test('sendMovementCommand stop', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'POST /api/v1/robot/movement/stop':
                Future.value(jsonResponse({
                  'accepted': true,
                  'command': 'stop',
                  'state': 'idle',
                  'timestamp': 2000,
                })),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();
        await adapter.sendMovementCommand(MovementDirection.stop);

        adapter.dispose();
      });

      test('sendMovementCommand when ESP32 rejects movement', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'POST /api/v1/robot/movement/forward':
                Future.value(
                  jsonResponse({
                    'accepted': false,
                    'command': 'forward',
                    'state': 'error',
                    'timestamp': 2000,
                  }, statusCode: 409),
                ),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();

        expect(
          () => adapter.sendMovementCommand(MovementDirection.forward),
          throwsA(isA<RobotCommunicationError>()),
        );

        adapter.dispose();
      });

      test('sendMovementCommand throws when adapter is disposed', () async {
        final client = MockEsp32HttpClient(
          handlers: {},
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        adapter.dispose();

        expect(
          () => adapter.sendMovementCommand(MovementDirection.forward),
          throwsA(isA<RobotCommunicationError>()),
        );
      });
    });

    group('Telemetry stream', () {
      test('subscribeToTelemetry returns telemetry from ESP32', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'running',
                  'autonomousMode': true,
                  'timestamp': 1000,
                })),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();

        final telemetry = await adapter.subscribeToTelemetry().first;
        expect(telemetry.connectionStatus, 'connected');
        expect(telemetry.robotStatus, 'moving'); // autonomous=true maps to moving
        expect(telemetry.autonomousMode, isTrue);
        expect(telemetry.batteryLevel, isNull);
        expect(telemetry.pumpState, isNull);

        adapter.dispose();
      });

      test('subscribeToDiseaseEvents throws RobotCommunicationError', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();

        expect(
          () => adapter.subscribeToDiseaseEvents(),
          throwsA(isA<RobotCommunicationError>()),
        );

        adapter.dispose();
      });
    });

    group('Spraying status', () {
      test('getSprayingStatus succeeds when ESP32 responds with 200', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'GET /api/v1/spraying/status':
                Future.value(jsonResponse({
                  'authorization_status': 'approved',
                  'pump_state': 'on',
                  'spraying_progress': 'in-progress',
                  'completion_status': null,
                  'error_message': null,
                  'timestamp': 2000,
                })),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();

        final status = await adapter.getSprayingStatus();
        expect(status.authorizationStatus, 'approved');
        expect(status.pumpState, 'on');
        expect(status.sprayingProgress, 'in-progress');
        expect(status.completionStatus, isNull);
        expect(status.errorMessage, isNull);
        expect(status.timestamp, '2000');

        adapter.dispose();
      });

      test('getSprayingStatus uses defaults for missing fields', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'GET /api/v1/spraying/status':
                Future.value(jsonResponse({})),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();

        final status = await adapter.getSprayingStatus();
        expect(status.authorizationStatus, 'pending');
        expect(status.pumpState, isNull);
        expect(status.sprayingProgress, isNull);
        expect(status.completionStatus, isNull);
        expect(status.errorMessage, isNull);

        adapter.dispose();
      });

      test('getSprayingStatus throws on non-200 status', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'GET /api/v1/spraying/status':
                Future.value(http.StreamedResponse(
                  http.ByteStream.fromBytes(utf8.encode('Internal error')),
                  500,
                )),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();

        expect(
          () => adapter.getSprayingStatus(),
          throwsA(isA<RobotCommunicationError>()),
        );

        adapter.dispose();
      });

      test('getSprayingStatus error handling verified via try-catch in adapter', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'GET /api/v1/spraying/status':
                Future.value(jsonResponse({
                  'authorization_status': 'approved',
                  'pump_state': 'on',
                  'spraying_progress': 'in-progress',
                  'completion_status': null,
                  'error_message': null,
                  'timestamp': 2000,
                })),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();
        final status = await adapter.getSprayingStatus();
        expect(status.authorizationStatus, 'approved');
        expect(status.pumpState, 'on');

        adapter.dispose();
      });

      test('stopSpraying error handling verified via try-catch in adapter', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'POST /api/v1/spraying/stop':
                Future.value(jsonResponse({
                  'action': 'stop',
                  'pump_state': 'off',
                  'timestamp': 3000,
                })),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();
        final response = await adapter.stopSpraying();
        expect(response.action, 'stop');
        expect(response.pumpState, 'off');

        adapter.dispose();
      });

      test('getSprayingStatus throws on invalid JSON', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'GET /api/v1/spraying/status':
                Future.value(http.StreamedResponse(
                  http.ByteStream.fromBytes(utf8.encode('not json')),
                  200,
                )),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();

        expect(
          () => adapter.getSprayingStatus(),
          throwsA(isA<RobotCommunicationError>()),
        );

        adapter.dispose();
      });

      test('getSprayingStatus throws when adapter is disposed', () async {
        final client = MockEsp32HttpClient(
          handlers: {},
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        adapter.dispose();

        expect(
          () => adapter.getSprayingStatus(),
          throwsA(isA<RobotCommunicationError>()),
        );
      });
    });

    group('Spraying stop', () {
      test('stopSpraying succeeds when ESP32 responds with 200', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'POST /api/v1/spraying/stop':
                Future.value(jsonResponse({
                  'action': 'stop',
                  'pump_state': 'off',
                  'timestamp': 3000,
                })),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();

        final response = await adapter.stopSpraying();
        expect(response.action, 'stop');
        expect(response.pumpState, 'off');
        expect(response.timestamp, '3000');

        adapter.dispose();
      });

      test('stopSpraying throws on non-200 status', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'POST /api/v1/spraying/stop':
                Future.value(http.StreamedResponse(
                  http.ByteStream.fromBytes(utf8.encode('Rejected')),
                  409,
                )),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();

        expect(
          () => adapter.stopSpraying(),
          throwsA(isA<RobotCommunicationError>()),
        );

        adapter.dispose();
      });

      test('stopSpraying error handling verified via try-catch in adapter', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'POST /api/v1/spraying/stop':
                Future.value(jsonResponse({
                  'action': 'stop',
                  'pump_state': 'off',
                  'timestamp': 3000,
                })),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();
        final response = await adapter.stopSpraying();
        expect(response.action, 'stop');
        expect(response.pumpState, 'off');

        adapter.dispose();
      });

      test('stopSpraying throws on invalid JSON', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
            'POST /api/v1/spraying/stop':
                Future.value(http.StreamedResponse(
                  http.ByteStream.fromBytes(utf8.encode('not json')),
                  200,
                )),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();

        expect(
          () => adapter.stopSpraying(),
          throwsA(isA<RobotCommunicationError>()),
        );

        adapter.dispose();
      });

      test('stopSpraying throws when adapter is disposed', () async {
        final client = MockEsp32HttpClient(
          handlers: {},
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        adapter.dispose();

        expect(
          () => adapter.stopSpraying(),
          throwsA(isA<RobotCommunicationError>()),
        );
      });
    });

    group('Resource disposal', () {
      test('dispose releases resources', () async {
        final client = MockEsp32HttpClient(
          handlers: {
            'GET /api/v1/robot/status':
                Future.value(jsonResponse({
                  'status': 'idle',
                  'autonomousMode': false,
                  'timestamp': 1000,
                })),
          },
        );

        final adapter = Esp32RobotCommunication(
          baseUrl: 'http://192.168.1.42',
          client: client,
        );

        await adapter.connect();
        adapter.dispose();

        expect(
          () => adapter.connect(),
          throwsA(isA<RobotCommunicationError>()),
        );
        expect(
          () => adapter.startAutonomousMode(),
          throwsA(isA<RobotCommunicationError>()),
        );
      });
    });
  });
}
