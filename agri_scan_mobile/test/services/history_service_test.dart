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

    test('loadHistory handles invalid JSON gracefully', () async {
      // Manually insert invalid JSON
      await prefs.setStringList('agri_scan_prediction_history', ['not valid json']);

      final service = HistoryService(prefs);
      final entries = await service.loadHistory();

      expect(entries, isEmpty);
    });
  });
}
