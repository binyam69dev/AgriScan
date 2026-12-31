import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:agri_scan_mobile/screens/robot_drone_monitoring_screen.dart';

void main() {
  group('RobotDroneMonitoringScreen', () {
    testWidgets('renders simulation mode header', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen()),
      );

      expect(find.text('Robot / Drone Monitoring'), findsOneWidget);
    });

    testWidgets('shows simulation mode disclaimer', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen()),
      );

      expect(find.textContaining('Simulation mode'), findsOneWidget);
      expect(find.textContaining('all values are simulated'), findsOneWidget);
    });

    testWidgets('shows robot and drone status as simulated', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen()),
      );

      expect(find.text('Robot'), findsOneWidget);
      expect(find.text('Drone'), findsOneWidget);
      expect(find.text('Simulated'), findsNWidgets(4));
    });

    testWidgets('shows battery indicator with simulated value', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen()),
      );

      expect(find.text('Battery'), findsOneWidget);
      expect(find.textContaining('85%'), findsOneWidget);
    });

    testWidgets('shows sensor readings as simulated', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen()),
      );

      expect(find.text('Sensor Readings'), findsOneWidget);
      expect(find.text('Temperature: 22.5°C'), findsOneWidget);
    });

    testWidgets('shows camera placeholder', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen()),
      );

      expect(find.text('Camera Stream'), findsOneWidget);
      expect(find.text('No live stream'), findsOneWidget);
    });

    testWidgets('shows disabled movement controls', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen()),
      );

      expect(find.text('Movement Controls'), findsOneWidget);
    });

    testWidgets('shows disabled emergency stop with disclaimer', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen()),
      );

      expect(find.text('Emergency Stop'), findsOneWidget);
      expect(find.textContaining('this button does not control'), findsOneWidget);
    });

    testWidgets('shows important notice disclaimer', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: RobotDroneMonitoringScreen()),
      );

      expect(find.text('Important Notice'), findsOneWidget);
      expect(find.textContaining('All values displayed on this screen are simulated'), findsOneWidget);
    });
  });
}
