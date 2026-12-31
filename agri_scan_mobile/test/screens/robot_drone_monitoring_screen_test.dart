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
  Future<ImageCaptureResult> requestCameraCapture() async {
    throw ImageCaptureError('Not implemented in mock');
  }

  @override
  Future<PumpResponse> requestPumpControl(bool on) async {
    throw CommandRejectedError('Not implemented in mock');
  }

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
      timestamp: DateTime.now().toIso8601String(),
    ),
  );

  @override
  Stream<DiseaseEvent> subscribeToDiseaseEvents() => Stream.empty();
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

    testWidgets('shows disabled emergency stop with disclaimer', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: mockRobotCommunication)),
      );

      expect(find.text('Emergency Stop'), findsOneWidget);
      expect(find.textContaining('this button does not control'), findsOneWidget);
    });

    testWidgets('shows important notice disclaimer', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen(robotCommunication: mockRobotCommunication)),
      );

      expect(find.text('Important Notice'), findsOneWidget);
      expect(find.textContaining('All values displayed on this screen are simulated'), findsOneWidget);
    });
  });
}
