import 'package:flutter_test/flutter_test.dart';
import 'package:agri_scan_mobile/models/prediction_history_entry.dart';

void main() {
  group('PredictionHistoryEntry', () {
    test('toJson and fromJson round-trip correctly', () {
      final original = PredictionHistoryEntry(
        label: 'healthy',
        confidence: 0.92,
        provider: 'keras',
        isUncertain: false,
        timestamp: DateTime(2026, 12, 30, 10, 30, 0),
        imagePath: '/data/prediction_123.png',
      );

      final json = original.toJson();
      final restored = PredictionHistoryEntry.fromJson(json);

      expect(restored, isNotNull);
      expect(restored!.label, 'healthy');
      expect(restored.confidence, 0.92);
      expect(restored.provider, 'keras');
      expect(restored.isUncertain, false);
      expect(restored.timestamp, DateTime(2026, 12, 30, 10, 30, 0));
      expect(restored.imagePath, '/data/prediction_123.png');
    });

    test('fromJson returns null for null input', () {
      expect(PredictionHistoryEntry.fromJson(null), isNull);
    });

    test('fromJson returns null for missing timestamp', () {
      expect(PredictionHistoryEntry.fromJson({'label': 'test'}), isNull);
    });

    test('fromJson returns null for invalid timestamp format', () {
      expect(PredictionHistoryEntry.fromJson({'timestamp': 'not-a-date'}), isNull);
    });

    test('fromJson returns null for invalid field types', () {
      final invalidLabel = {'label': 123, 'timestamp': '2026-12-30T10:30:00.000Z'};
      expect(PredictionHistoryEntry.fromJson(invalidLabel), isNull);

      final invalidConfidence = {'label': 'test', 'confidence': 'high', 'timestamp': '2026-12-30T10:30:00.000Z'};
      expect(PredictionHistoryEntry.fromJson(invalidConfidence), isNull);
    });

    test('fromJson handles optional fields as null', () {
      final json = {'timestamp': '2026-12-30T10:30:00.000Z'};

      final result = PredictionHistoryEntry.fromJson(json);

      expect(result, isNotNull);
      expect(result!.label, isNull);
      expect(result.confidence, isNull);
      expect(result.provider, isNull);
      expect(result.isUncertain, isNull);
      expect(result.imagePath, isNull);
      // DateTime.parse returns UTC, compare millisSinceEpoch
      expect(result.timestamp.millisecondsSinceEpoch,
          DateTime.utc(2026, 12, 30, 10, 30, 0, 0).millisecondsSinceEpoch);
    });

    test('toString includes key fields', () {
      final entry = PredictionHistoryEntry(
        label: 'diseased',
        confidence: 0.75,
        provider: 'mock',
        isUncertain: true,
        timestamp: DateTime(2026, 12, 30),
        imagePath: '/data/img.png',
      );

      expect(entry.toString(), contains('diseased'));
      expect(entry.toString(), contains('0.75'));
      expect(entry.toString(), contains('mock'));
    });

    test('source defaults to manual', () {
      final entry = PredictionHistoryEntry(
        label: 'healthy',
        timestamp: DateTime(2026, 12, 30),
      );

      expect(entry.source, 'manual');
    });

    test('source can be set to robot', () {
      final entry = PredictionHistoryEntry(
        label: 'diseased',
        timestamp: DateTime(2026, 12, 30),
        source: 'robot',
      );

      expect(entry.source, 'robot');
    });

    test('toJson and fromJson round-trip preserves source', () {
      final original = PredictionHistoryEntry(
        label: 'early_blight',
        confidence: 0.78,
        provider: 'keras',
        isUncertain: true,
        timestamp: DateTime(2026, 12, 30, 10, 30, 0),
        imagePath: '/data/prediction_456.png',
        source: 'robot',
      );

      final json = original.toJson();
      expect(json['source'], 'robot');

      final restored = PredictionHistoryEntry.fromJson(json);

      expect(restored, isNotNull);
      expect(restored!.source, 'robot');
    });

    test('fromJson without source defaults to manual', () {
      final json = {
        'timestamp': '2026-12-30T10:30:00.000Z',
        'label': 'healthy',
      };

      final result = PredictionHistoryEntry.fromJson(json);

      expect(result, isNotNull);
      expect(result!.source, 'manual');
    });

    test('fromJson with null source defaults to manual', () {
      final json = {
        'timestamp': '2026-12-30T10:30:00.000Z',
        'label': 'healthy',
        'source': null,
      };

      final result = PredictionHistoryEntry.fromJson(json);

      expect(result, isNotNull);
      expect(result!.source, 'manual');
    });
  });
}
