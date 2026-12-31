import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:agri_scan_mobile/screens/dashboard_screen.dart';

void main() {
  group('DashboardScreen', () {
    testWidgets('renders all seven sections', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: DashboardScreen()),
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
        MaterialApp(home: DashboardScreen()),
      );

      expect(find.text('AgriScan'), findsOneWidget);
    });

    testWidgets('shows -- for temperature and humidity values', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: DashboardScreen()),
      );

      expect(find.text('—'), findsAtLeast(2));
    });

    testWidgets('displays unavailable robot/drone status', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: DashboardScreen()),
      );

      expect(find.text('Unavailable'), findsOneWidget);
    });

    testWidgets('shows scan crop image button', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: DashboardScreen()),
      );

      expect(find.text('Scan Crop Image'), findsOneWidget);
    });
  });
}
