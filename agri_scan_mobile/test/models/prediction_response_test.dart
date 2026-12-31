import 'package:flutter_test/flutter_test.dart';
import 'package:agri_scan_mobile/models/prediction_response.dart';

void main() {
  group('PredictionResponse', () {
    test('fromJson parses valid JSON correctly', () {
      final json = {
        'label': 'healthy',
        'confidence': 0.95,
        'provider': 'keras',
        'is_uncertain': false,
      };

      final result = PredictionResponse.fromJson(json);

      expect(result, isNotNull);
      expect(result!.label, 'healthy');
      expect(result.confidence, 0.95);
      expect(result.provider, 'keras');
      expect(result.isUncertain, false);
    });

    test('fromJson handles integer confidence', () {
      final json = {
        'label': 'diseased',
        'confidence': 1,
        'provider': 'mock',
        'is_uncertain': true,
      };

      final result = PredictionResponse.fromJson(json);

      expect(result, isNotNull);
      expect(result!.label, 'diseased');
      expect(result.confidence, 1.0);
      expect(result.provider, 'mock');
      expect(result.isUncertain, true);
    });

    test('fromJson returns null for null input', () {
      expect(PredictionResponse.fromJson(null), isNull);
    });

    test('fromJson returns null for missing required fields', () {
      final result = PredictionResponse.fromJson({});
      expect(result, isNotNull);
      expect(result!.label, isNull);
      expect(result!.confidence, isNull);
    });

    test('fromJson returns null for invalid field types', () {
      final invalidLabel = {'label': 123, 'confidence': 0.5};
      expect(PredictionResponse.fromJson(invalidLabel), isNull);

      final invalidConfidence = {'label': 'test', 'confidence': 'high'};
      expect(PredictionResponse.fromJson(invalidConfidence), isNull);

      final invalidProvider = {'label': 'test', 'confidence': 0.5, 'provider': 42};
      expect(PredictionResponse.fromJson(invalidProvider), isNull);

      final invalidUncertain = {'label': 'test', 'confidence': 0.5, 'is_uncertain': 'yes'};
      expect(PredictionResponse.fromJson(invalidUncertain), isNull);
    });

    test('fromJson handles optional fields as null', () {
      final json = {'label': 'healthy'};

      final result = PredictionResponse.fromJson(json);

      expect(result, isNotNull);
      expect(result!.label, 'healthy');
      expect(result.confidence, isNull);
      expect(result.provider, isNull);
      expect(result.isUncertain, isNull);
    });

    test('toString includes key fields', () {
      final response = PredictionResponse(
        label: 'healthy',
        confidence: 0.88,
        provider: 'keras',
        isUncertain: false,
      );

      expect(response.toString(), contains('healthy'));
      expect(response.toString(), contains('0.88'));
      expect(response.toString(), contains('keras'));
    });
  });
}
