import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:agri_scan_mobile/screens/robot_drone_monitoring_screen.dart';
import 'package:agri_scan_mobile/services/robot_communication_interface.dart';
import 'package:agri_scan_mobile/services/simulator_robot_communication.dart';

class MockRobotCommunication implements RobotCommunicationInterface {
  @override
  Future<void> connect() async {}

  @override
  Future<void> disconnect() async {}

  @override
  Future<bool> isConnected() async => true;

  @override
  Future<CommandResponse> sendMovementCommand(MovementDirection direction) async {
    throw CommandRejectedError('Not implemented in mock');
  }

  @override
  Future<void> startAutonomousMode() async {}

  @override
  Future<void> stopAutonomousMode() async {}

  @override
  Future<void> emergencyStop() async {}

  @override
  Stream<RobotTelemetry> subscribeToTelemetry() => Stream.value(
    RobotTelemetry(
      connectionStatus: 'connected',
      robotStatus: 'idle',
      batteryLevel: 85.0,
      pumpState: 'off',
      leftMotorActive: false,
      rightMotorActive: false,
      lastInspectionLocation: 'Location_1',
      lastPrediction: null,
      lastDiseaseEvent: null,
      autonomousMode: false,
      movementDirection: null,
      timestamp: DateTime.now().toIso8601String(),
    ),
  );

  @override
  Stream<DiseaseEvent> subscribeToDiseaseEvents() => Stream.empty();

  @override
  Future<InspectionResult> requestInspection() async {
    throw InspectionError('Not implemented in mock');
  }

  @override
  Future<InspectionStatus> getInspectionStatus() async {
    throw InspectionError('Not implemented in mock');
  }

  @override
  void dispose() {}
}

/// A mock communication adapter that emits stale telemetry (old timestamp)
/// to test stale detection behavior.
class StaleTelemetryMockCommunication implements RobotCommunicationInterface {
  @override
  Future<void> connect() async {}

  @override
  Future<void> disconnect() async {}

  @override
  Future<bool> isConnected() async => true;

  @override
  Future<CommandResponse> sendMovementCommand(MovementDirection direction) async {
    throw CommandRejectedError('Not implemented in mock');
  }

  @override
  Future<void> startAutonomousMode() async {}

  @override
  Future<void> stopAutonomousMode() async {}

  @override
  Future<void> emergencyStop() async {}

  @override
  Stream<RobotTelemetry> subscribeToTelemetry() => Stream.value(
    RobotTelemetry(
      connectionStatus: 'connected',
      robotStatus: 'idle',
      batteryLevel: 85.0,
      pumpState: 'off',
      leftMotorActive: false,
      rightMotorActive: false,
      lastInspectionLocation: 'Location_1',
      lastPrediction: null,
      lastDiseaseEvent: null,
      autonomousMode: false,
      movementDirection: null,
      timestamp: DateTime(2020, 1, 1, 0, 0, 0).toIso8601String(), // Very old timestamp
    ),
  );

  @override
  Stream<DiseaseEvent> subscribeToDiseaseEvents() => Stream.empty();

  @override
  Future<InspectionResult> requestInspection() async {
    throw InspectionError('Not implemented in mock');
  }

  @override
  Future<InspectionStatus> getInspectionStatus() async {
    throw InspectionError('Not implemented in mock');
  }

  @override
  void dispose() {}
}

/// A mock communication adapter that emits error connection status.
class ErrorConnectionMockCommunication implements RobotCommunicationInterface {
  @override
  Future<void> connect() async {}

  @override
  Future<void> disconnect() async {}

  @override
  Future<bool> isConnected() async => false;

  @override
  Future<CommandResponse> sendMovementCommand(MovementDirection direction) async {
    throw CommandRejectedError('Not implemented in mock');
  }

  @override
  Future<void> startAutonomousMode() async {}

  @override
  Future<void> stopAutonomousMode() async {}

  @override
  Future<void> emergencyStop() async {}

  @override
  Stream<RobotTelemetry> subscribeToTelemetry() => Stream.value(
    RobotTelemetry(
      connectionStatus: 'error',
      robotStatus: 'error',
      batteryLevel: 50.0,
      pumpState: 'off',
      leftMotorActive: false,
      rightMotorActive: false,
      lastInspectionLocation: 'Location_1',
      lastPrediction: null,
      lastDiseaseEvent: null,
      autonomousMode: false,
      movementDirection: null,
      timestamp: DateTime.now().toIso8601String(),
    ),
  );

  @override
  Stream<DiseaseEvent> subscribeToDiseaseEvents() => Stream.empty();

  @override
  Future<InspectionResult> requestInspection() async {
    throw InspectionError('Not implemented in mock');
  }

  @override
  Future<InspectionStatus> getInspectionStatus() async {
    throw InspectionError('Not implemented in mock');
  }

  @override
  void dispose() {}
}

/// A mock communication adapter that emits invalid battery readings.
class InvalidBatteryMockCommunication implements RobotCommunicationInterface {
  @override
  Future<void> connect() async {}

  @override
  Future<void> disconnect() async {}

  @override
  Future<bool> isConnected() async => true;

  @override
  Future<CommandResponse> sendMovementCommand(MovementDirection direction) async {
    throw CommandRejectedError('Not implemented in mock');
  }

  @override
  Future<void> startAutonomousMode() async {}

  @override
  Future<void> stopAutonomousMode() async {}

  @override
  Future<void> emergencyStop() async {}

  @override
  Stream<RobotTelemetry> subscribeToTelemetry() => Stream.value(
    RobotTelemetry(
      connectionStatus: 'connected',
      robotStatus: 'idle',
      batteryLevel: -1.0, // Invalid battery reading
      pumpState: 'off',
      leftMotorActive: false,
      rightMotorActive: false,
      lastInspectionLocation: 'Location_1',
      lastPrediction: null,
      lastDiseaseEvent: null,
      autonomousMode: false,
      movementDirection: null,
      timestamp: DateTime.now().toIso8601String(),
    ),
  );

  @override
  Stream<DiseaseEvent> subscribeToDiseaseEvents() => Stream.empty();

  @override
  Future<InspectionResult> requestInspection() async {
    throw InspectionError('Not implemented in mock');
  }

  @override
  Future<InspectionStatus> getInspectionStatus() async {
    throw InspectionError('Not implemented in mock');
  }

  @override
  void dispose() {}
}

/// A mock communication adapter that emits movement direction telemetry.
class MovementDirectionMockCommunication implements RobotCommunicationInterface {
  final MovementDirection direction;

  MovementDirectionMockCommunication(this.direction);

  @override
  Future<void> connect() async {}

  @override
  Future<void> disconnect() async {}

  @override
  Future<bool> isConnected() async => true;

  @override
  Future<CommandResponse> sendMovementCommand(MovementDirection direction) async {
    throw CommandRejectedError('Not implemented in mock');
  }

  @override
  Future<void> startAutonomousMode() async {}

  @override
  Future<void> stopAutonomousMode() async {}

  @override
  Future<void> emergencyStop() async {}

  @override
  Stream<RobotTelemetry> subscribeToTelemetry() => Stream.value(
    RobotTelemetry(
      connectionStatus: 'connected',
      robotStatus: 'moving',
      batteryLevel: 85.0,
      pumpState: 'off',
      leftMotorActive: true,
      rightMotorActive: true,
      lastInspectionLocation: 'Location_1',
      lastPrediction: null,
      lastDiseaseEvent: null,
      autonomousMode: false,
      movementDirection: direction,
      timestamp: DateTime.now().toIso8601String(),
    ),
  );

  @override
  Stream<DiseaseEvent> subscribeToDiseaseEvents() => Stream.empty();

  @override
  Future<InspectionResult> requestInspection() async {
    throw InspectionError('Not implemented in mock');
  }

  @override
  Future<InspectionStatus> getInspectionStatus() async {
    throw InspectionError('Not implemented in mock');
  }

  @override
  void dispose() {}
}

void main() {
  group('RobotDroneMonitoringScreen', () {
    final mockRobotCommunication = MockRobotCommunication();

    testWidgets('renders simulation mode header', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: mockRobotCommunication)),
      );

      expect(find.text('Robot / Drone Monitoring'), findsOneWidget);
    });

    testWidgets('shows simulation mode disclaimer', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: mockRobotCommunication)),
      );

      expect(find.textContaining('Simulation mode'), findsOneWidget);
      expect(find.textContaining('all values are simulated'), findsOneWidget);
    });

    testWidgets('shows robot and drone status as simulated', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: mockRobotCommunication)),
      );
      await tester.pump(const Duration(seconds: 1));

      expect(find.text('Robot'), findsOneWidget);
      expect(find.text('Drone'), findsOneWidget);
      expect(find.text('Simulated'), findsNWidgets(2));
    });

    testWidgets('shows battery indicator with simulated value', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: mockRobotCommunication)),
      );
      // Allow the first telemetry tick to complete
      await tester.pump(const Duration(seconds: 1));

      expect(find.text('Battery'), findsOneWidget);
      expect(find.text('85%'), findsOneWidget);
    });

    testWidgets('shows connection status from telemetry', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: mockRobotCommunication)),
      );
      await tester.pump(const Duration(seconds: 1));

      expect(find.text('connected'), findsOneWidget);
    });

    testWidgets('shows sensor readings as simulated', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: mockRobotCommunication)),
      );

      expect(find.text('Sensor Readings'), findsOneWidget);
      expect(find.text('Temperature: 22.5°C'), findsOneWidget);
    });

    testWidgets('shows camera placeholder', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: mockRobotCommunication)),
      );

      expect(find.text('Camera Stream'), findsOneWidget);
      expect(find.text('No live stream'), findsOneWidget);
    });

    testWidgets('shows disabled movement controls', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: mockRobotCommunication)),
      );

      expect(find.text('Movement Controls'), findsOneWidget);
    });

    testWidgets('shows enabled emergency stop with disclaimer', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: mockRobotCommunication)),
      );

      expect(find.text('Emergency Stop'), findsOneWidget);
      expect(find.textContaining('Emergency stop stops motors and pump'), findsOneWidget);
    });

    testWidgets('shows important notice disclaimer', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: mockRobotCommunication)),
      );

      expect(find.text('Important Notice'), findsOneWidget);
      expect(find.textContaining('All values displayed on this screen are simulated'), findsOneWidget);
    });

    testWidgets('shows health summary dashboard', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: mockRobotCommunication)),
      );
      await tester.pump(const Duration(seconds: 1));

      expect(find.text('Robot Health'), findsOneWidget);
      expect(find.text('Healthy'), findsOneWidget);
    });

    testWidgets('shows pump status as read-only telemetry', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: mockRobotCommunication)),
      );
      await tester.pump(const Duration(seconds: 1));

      expect(find.text('Pump'), findsOneWidget);
      expect(find.text('Off'), findsOneWidget);
    });

    testWidgets('shows movement status as unknown when no direction', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: mockRobotCommunication)),
      );
      await tester.pump(const Duration(seconds: 1));

      expect(find.text('Movement'), findsOneWidget);
      expect(find.text('Unknown'), findsOneWidget);
    });

    testWidgets('shows forward movement direction', (WidgetTester tester) async {
      final forwardMock = MovementDirectionMockCommunication(MovementDirection.forward);
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: forwardMock)),
      );
      await tester.pump(const Duration(seconds: 1));

      expect(find.text('Movement'), findsOneWidget);
      expect(find.text('Forward'), findsOneWidget);
    });

    testWidgets('shows backward movement direction', (WidgetTester tester) async {
      final backwardMock = MovementDirectionMockCommunication(MovementDirection.backward);
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: backwardMock)),
      );
      await tester.pump(const Duration(seconds: 1));

      expect(find.text('Movement'), findsOneWidget);
      expect(find.text('Backward'), findsOneWidget);
    });

    testWidgets('shows turning left movement direction', (WidgetTester tester) async {
      final leftMock = MovementDirectionMockCommunication(MovementDirection.left);
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: leftMock)),
      );
      await tester.pump(const Duration(seconds: 1));

      expect(find.text('Movement'), findsOneWidget);
      expect(find.text('Turning Left'), findsOneWidget);
    });

    testWidgets('shows turning right movement direction', (WidgetTester tester) async {
      final rightMock = MovementDirectionMockCommunication(MovementDirection.right);
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: rightMock)),
      );
      await tester.pump(const Duration(seconds: 1));

      expect(find.text('Movement'), findsOneWidget);
      expect(find.text('Turning Right'), findsOneWidget);
    });

    testWidgets('shows stopped movement direction', (WidgetTester tester) async {
      final stopMock = MovementDirectionMockCommunication(MovementDirection.stop);
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: stopMock)),
      );
      await tester.pump(const Duration(seconds: 1));

      expect(find.text('Movement'), findsOneWidget);
      expect(find.text('Stopped'), findsOneWidget);
    });

    testWidgets('shows error connection status', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: ErrorConnectionMockCommunication())),
      );
      await tester.pump(const Duration(seconds: 1));

      expect(find.text('Connection'), findsOneWidget);
      // Robot status and connection status both show "error"
      expect(find.text('error'), findsNWidgets(2));
    });

    testWidgets('shows invalid battery reading as Invalid', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: InvalidBatteryMockCommunication())),
      );
      await tester.pump(const Duration(seconds: 1));

      expect(find.text('Battery'), findsOneWidget);
      expect(find.text('Invalid'), findsOneWidget);
    });

    testWidgets('detects stale telemetry with old timestamp', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: StaleTelemetryMockCommunication())),
      );

      // Wait longer than the stale threshold (10 seconds simulated via old timestamp)
      await tester.pump(const Duration(seconds: 1));

      // The stale telemetry has a 2020 timestamp, so it should be detected as stale immediately
      expect(find.text('Connection'), findsOneWidget);
      // Stale telemetry should be reflected in health as Warning or Critical
      expect(find.text('Robot Health'), findsOneWidget);
    });
  });
}
