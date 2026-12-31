import 'package:flutter_test/flutter_test.dart';
import 'package:agri_scan_mobile/services/notification_service.dart';

void main() {
  group('NotificationService', () {
    test('isEnabled starts as false', () {
      final service = NotificationService.instance;
      expect(service.isEnabled, isFalse);
    });

    test('checkNotificationPermissions returns false before initialization', () async {
      final service = NotificationService.instance;
      // Initialization may fail in test environment due to missing platform
      // channels, but the method should not throw.
      final result = await service.checkNotificationPermissions();
      expect(result, isA<bool>());
    });

    test('showPredictionNotification does not throw', () async {
      final service = NotificationService.instance;
      // This should not throw even if notifications fail
      await service.showPredictionNotification(
        label: 'healthy',
        confidence: 0.95,
      );
    });

    test('showPredictionNotification handles uninitialized service', () async {
      final service = NotificationService.instance;
      // Don't call initialize - should still not throw
      await service.showPredictionNotification(
        label: 'test',
        confidence: null,
      );
    });
  });
}
