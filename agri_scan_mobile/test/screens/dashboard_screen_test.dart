import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:agri_scan_mobile/screens/dashboard_screen.dart';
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
  Stream<RobotTelemetry> subscribeToTelemetry() => Stream.empty();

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

  @override
  void dispose() {}
}

void main() {
  group('DashboardScreen', () {
    final mockRobotCommunication = MockRobotCommunication();

    testWidgets('renders all seven sections', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: DashboardScreen(robotCommunication: mockRobotCommunication)),
      );

      // Verify all section titles are present
      expect(find.text('Environmental Status'), findsOneWidget);
      expect(find.text('Robot / Drone Status'), findsOneWidget);
      expect(find.text('Live Crop View'), findsOneWidget);
      expect(find.text('Robot / Drone Controls'), findsOneWidget);
      expect(find.text('Crop Health & Prediction'), findsOneWidget);
      expect(find.text('Notifications'), findsOneWidget);
    });

    testWidgets('displays AgriScan themed header', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: DashboardScreen(robotCommunication: mockRobotCommunication)),
      );

      expect(find.text('AgriScan'), findsOneWidget);
    });

    testWidgets('shows -- for temperature and humidity values', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: DashboardScreen(robotCommunication: mockRobotCommunication)),
      );

      expect(find.text('—'), findsAtLeast(2));
    });

    testWidgets('displays unavailable robot/drone status', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: DashboardScreen(robotCommunication: mockRobotCommunication)),
      );

      expect(find.text('Unavailable'), findsOneWidget);
    });

    testWidgets('shows scan crop image button', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: DashboardScreen(robotCommunication: mockRobotCommunication)),
      );

      expect(find.text('Scan Crop Image'), findsOneWidget);
    });
  });
}
