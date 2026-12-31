import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:agri_scan_mobile/services/history_service.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  late SharedPreferences prefs;

  group('HistoryService', () {
    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      prefs = await SharedPreferences.getInstance();
      await prefs.clear();
    });

    test('savePrediction and loadHistory round-trip', () async {
      final service = HistoryService(prefs);

      final saved = await service.savePrediction(
        label: 'healthy',
        confidence: 0.95,
        provider: 'keras',
        isUncertain: false,
        imageFile: null,
      );

      expect(saved, isTrue);

      final entries = await service.loadHistory();
      expect(entries.length, 1);
      expect(entries[0].label, 'healthy');
      expect(entries[0].confidence, 0.95);
      expect(entries[0].provider, 'keras');
      expect(entries[0].isUncertain, false);
    });

    test('deleteEntry removes entry', () async {
      final service = HistoryService(prefs);

      await service.savePrediction(
        label: 'healthy',
        confidence: 0.95,
        provider: 'keras',
        isUncertain: false,
        imageFile: null,
      );

      await service.savePrediction(
        label: 'diseased',
        confidence: 0.85,
        provider: 'mock',
        isUncertain: true,
        imageFile: null,
      );

      expect((await service.loadHistory()).length, 2);

      final deleted = await service.deleteEntry(0);
      expect(deleted, isTrue);

      final entries = await service.loadHistory();
      expect(entries.length, 1);
      expect(entries[0].label, 'healthy');
    });

    test('deleteEntry returns false for invalid index', () async {
      final service = HistoryService(prefs);

      final deleted = await service.deleteEntry(5);
      expect(deleted, isFalse);
    });

    test('loadHistory returns empty list when no data', () async {
      final service = HistoryService(prefs);

      final entries = await service.loadHistory();
      expect(entries, isEmpty);
    });

    test('clearAll removes all entries', () async {
      final service = HistoryService(prefs);

      await service.savePrediction(
        label: 'healthy',
        confidence: 0.95,
        provider: 'keras',
        isUncertain: false,
        imageFile: null,
      );

      final cleared = await service.clearAll();
      expect(cleared, isTrue);

      final entries = await service.loadHistory();
      expect(entries, isEmpty);
    });

    test('savePrediction stores source as manual by default', () async {
      final service = HistoryService(prefs);

      await service.savePrediction(
        label: 'healthy',
        confidence: 0.95,
        provider: 'keras',
        isUncertain: false,
        imageFile: null,
      );

      final entries = await service.loadHistory();
      expect(entries.length, 1);
      expect(entries[0].source, 'manual');
    });

    test('savePrediction stores source as robot when specified', () async {
      final service = HistoryService(prefs);

      await service.savePrediction(
        label: 'diseased',
        confidence: 0.88,
        provider: 'keras',
        isUncertain: true,
        imageFile: null,
        source: 'robot',
      );

      final entries = await service.loadHistory();
      expect(entries.length, 1);
      expect(entries[0].source, 'robot');
    });

    test('loadHistory reads old entries without source as manual', () async {
      // Manually insert an entry without a source field (legacy format)
      await prefs.setStringList(
        'agri_scan_prediction_history',
        [
          jsonEncode({
            'label': 'healthy',
            'confidence': 0.95,
            'provider': 'keras',
            'is_uncertain': false,
            'timestamp': DateTime(2026, 12, 30, 10, 30, 0).toIso8601String(),
            'image_path': null,
          }),
        ],
      );

      final service = HistoryService(prefs);
      final entries = await service.loadHistory();

      expect(entries.length, 1);
      expect(entries[0].source, 'manual');
    });

    test('loadHistory handles invalid JSON gracefully', () async {
      // Manually insert invalid JSON
      await prefs.setStringList('agri_scan_prediction_history', ['not valid json']);

      final service = HistoryService(prefs);
      final entries = await service.loadHistory();

      expect(entries, isEmpty);
    });
  });
}
