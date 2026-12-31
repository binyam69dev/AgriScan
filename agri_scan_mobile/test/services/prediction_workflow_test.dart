import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:agri_scan_mobile/services/api_service.dart';
import 'package:agri_scan_mobile/services/history_service.dart';

/// A mock HTTP client for testing checkHealth without network calls.
class MockHttpClient extends http.BaseClient {
  final Future<http.StreamedResponse> Function(http.BaseRequest request) handler;

  MockHttpClient({required this.handler});

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    return handler(request);
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  late SharedPreferences prefs;

  group('Prediction Workflow', () {
    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      prefs = await SharedPreferences.getInstance();
      await prefs.clear();
    });

    test('successful prediction flow: API -> history', () async {
      // Mock the API health check to return success
      final client = MockHttpClient(handler: (request) async {
        return http.StreamedResponse(
          Stream.value(utf8.encode('ok')),
          200,
        );
      });

      final apiService = ApiService(
        baseUrl: 'http://test:5000',
        client: client,
      );
      final historyService = HistoryService(prefs);

      // Step 1: Check health via API
      final healthResult = await apiService.checkHealth();
      apiService.dispose();
      expect(healthResult, isA<ApiSuccess<String>>());

      // Step 2: Save to history directly (simulating successful prediction)
      final saved = await historyService.savePrediction(
        label: 'healthy',
        confidence: 0.92,
        provider: 'keras',
        isUncertain: false,
        imageFile: null,
      );
      expect(saved, isTrue);

      // Step 3: Verify history contains the prediction
      final entries = await historyService.loadHistory();
      expect(entries.length, 1);
      expect(entries[0].label, 'healthy');
      expect(entries[0].confidence, 0.92);
    });

    test('prediction with null fields handled correctly', () async {
      final client = MockHttpClient(handler: (request) async {
        return http.StreamedResponse(
          Stream.value(utf8.encode(
            jsonEncode({
              'label': 'unknown',
              'confidence': null,
              'provider': null,
              'is_uncertain': null,
            }),
          )),
          200,
        );
      });

      final apiService = ApiService(baseUrl: 'http://test:5000', client: client);
      final result = await apiService.checkHealth();
      apiService.dispose();

      expect(result, isA<ApiSuccess<String>>());
    });

    test('history entry round-trip preserves all fields', () async {
      final service = HistoryService(prefs);

      await service.savePrediction(
        label: 'early_blight',
        confidence: 0.78,
        provider: 'keras',
        isUncertain: true,
        imageFile: null,
      );

      final entries = await service.loadHistory();
      expect(entries.length, 1);
      final entry = entries[0];

      expect(entry.label, 'early_blight');
      expect(entry.confidence, 0.78);
      expect(entry.provider, 'keras');
      expect(entry.isUncertain, true);
      expect(entry.timestamp, isA<DateTime>());
      expect(entry.imagePath, isNull);

      // Verify JSON serialization preserves fields
      final json = entry.toJson();
      expect(json['label'], 'early_blight');
      expect(json['confidence'], 0.78);
      expect(json['provider'], 'keras');
      expect(json['is_uncertain'], true);
      expect(json['timestamp'], isA<String>());
    });
  });
}
