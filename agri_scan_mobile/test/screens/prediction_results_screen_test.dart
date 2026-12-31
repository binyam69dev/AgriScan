import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:agri_scan_mobile/models/prediction_response.dart';
import 'package:agri_scan_mobile/screens/prediction_results_screen.dart';

void main() {
  group('PredictionResultsScreen', () {
    testWidgets('shows no prediction when null', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: PredictionResultsScreen(prediction: null)),
      );

      expect(find.text('No prediction result available.'), findsOneWidget);
    });

    testWidgets('displays prediction result fields', (WidgetTester tester) async {
      final prediction = PredictionResponse(
        label: 'healthy',
        confidence: 0.95,
        provider: 'keras',
        isUncertain: false,
      );

      await tester.pumpWidget(
        MaterialApp(home: PredictionResultsScreen(prediction: prediction)),
      );

      expect(find.text('Label'), findsOneWidget);
      expect(find.text('healthy'), findsOneWidget);
      expect(find.text('Confidence'), findsOneWidget);
      expect(find.text('95.0%'), findsOneWidget);
      expect(find.text('Provider'), findsOneWidget);
      expect(find.text('keras'), findsOneWidget);
      expect(find.text('Uncertainty'), findsOneWidget);
      expect(find.text('No'), findsOneWidget);
    });

    testWidgets('shows uncertain warning when isUncertain is true',
        (WidgetTester tester) async {
      final prediction = PredictionResponse(
        label: 'diseased',
        confidence: 0.60,
        provider: 'keras',
        isUncertain: true,
      );

      await tester.pumpWidget(
        MaterialApp(home: PredictionResultsScreen(prediction: prediction)),
      );

      expect(find.text('Yes'), findsOneWidget);
    });

    testWidgets('shows back to camera button', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: PredictionResultsScreen(prediction: null)),
      );

      expect(find.text('Back to Camera'), findsOneWidget);
    });
  });
}
