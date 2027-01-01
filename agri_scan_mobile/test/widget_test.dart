import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:agri_scan_mobile/app.dart';
import 'package:agri_scan_mobile/screens/dashboard_screen.dart';
import 'package:agri_scan_mobile/services/robot_controller.dart';
import 'package:agri_scan_mobile/services/simulator_robot_communication.dart';

void main() {
  testWidgets('AgriScanApp smoke test', (WidgetTester tester) async {
    await tester.pumpWidget(const AgriScanApp());
    expect(find.text('AgriScan'), findsOneWidget);
  });

  testWidgets('Screen disposal does not shut down controller', (WidgetTester tester) async {
    final controller = RobotController();
    controller.startAutonomousMode();

    final adapter = SimulatorRobotCommunication(controller: controller);

    await tester.pumpWidget(
      MaterialApp(home: DashboardScreen(robotCommunication: adapter)),
    );

    // Screen is mounted; controller remains alive and autonomous.
    // The screen does not own the controller.
    expect(controller.isAutonomous, isTrue);
    expect(controller.isShutdown, isFalse);

    // Remove the screen from the tree (disposes the screen widget).
    await tester.pumpWidget(const SizedBox());

    // Controller is NOT owned by the screen; it remains alive and autonomous.
    expect(controller.isAutonomous, isTrue);
    expect(controller.isShutdown, isFalse);

    adapter.dispose();
    controller.dispose();
  });

  testWidgets('App-level owner disposal shuts down controller', (WidgetTester tester) async {
    await tester.pumpWidget(const AgriScanApp());

    // Access the home state and its owned controller.
    final homeState = tester.state(find.byType(AgriScanHome)) as dynamic;
    final controller = homeState.robotController;

    controller.startAutonomousMode();
    expect(controller.isAutonomous, isTrue);
    expect(controller.isShutdown, isFalse);

    // Remove the app from the tree, triggering AgriScanHome.dispose()
    // which calls robotController.dispose() -> shutdown().
    await tester.pumpWidget(const SizedBox());

    // The application-level owner disposed the controller.
    expect(controller.isShutdown, isTrue);
    expect(controller.isAutonomous, isFalse);
    expect(controller.pumpState, isFalse);
  });
}
