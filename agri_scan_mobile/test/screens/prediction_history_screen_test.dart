import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:agri_scan_mobile/services/history_service.dart';
import 'package:agri_scan_mobile/screens/prediction_history_screen.dart';

void main() {
  group('PredictionHistoryScreen', () {
    testWidgets('shows empty state when no history', (WidgetTester tester) async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      await prefs.clear();

      await tester.pumpWidget(
        MaterialApp(home: PredictionHistoryScreen()),
      );

      await tester.pumpAndSettle();

      expect(find.text('No prediction history'), findsOneWidget);
    });

    testWidgets('shows history entries when available', (WidgetTester tester) async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      await prefs.clear();

      final service = HistoryService(prefs);
      await service.savePrediction(
        label: 'healthy',
        confidence: 0.95,
        provider: 'keras',
        isUncertain: false,
        imageFile: null,
      );

      await tester.pumpWidget(
        MaterialApp(home: PredictionHistoryScreen()),
      );

      await tester.pumpAndSettle();

      expect(find.text('healthy'), findsOneWidget);
      expect(find.textContaining('95.0%'), findsOneWidget);
    });

    testWidgets('shows delete confirmation', (WidgetTester tester) async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      await prefs.clear();

      final service = HistoryService(prefs);
      await service.savePrediction(
        label: 'healthy',
        confidence: 0.95,
        provider: 'keras',
        isUncertain: false,
        imageFile: null,
      );

      await tester.pumpWidget(
        MaterialApp(home: PredictionHistoryScreen()),
      );

      await tester.pumpAndSettle();

      await tester.tap(find.byIcon(Icons.delete).first);
      await tester.pumpAndSettle();

      expect(find.text('Delete prediction?'), findsOneWidget);
    });
  });
}
