import 'package:agriscan/data/models/app_settings.dart';
import 'package:agriscan/data/models/backend_connection.dart';
import 'package:agriscan/features/settings/settings_controller.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/fakes.dart';

void main() {
  group('SettingsController', () {
    test('loads persisted settings', () async {
      final InMemorySettingsRepository repository = InMemorySettingsRepository(
        const AppSettings(host: '192.168.1.10', port: 5050),
      );
      final SettingsController controller = SettingsController(
        settingsRepository: repository,
        healthRepository: FakeHealthRepository(),
      );

      expect(controller.isLoaded, isFalse);
      await controller.load();

      expect(controller.isLoaded, isTrue);
      expect(controller.settings.host, '192.168.1.10');
      expect(controller.settings.port, 5050);
      controller.dispose();
    });

    test('does not save an unconfigured address', () async {
      final InMemorySettingsRepository repository = InMemorySettingsRepository();
      final SettingsController controller = SettingsController(
        settingsRepository: repository,
        healthRepository: FakeHealthRepository(),
      );

      final bool saved = await controller.saveSettings(const AppSettings());

      expect(saved, isFalse);
      expect(repository.saveCount, 0);
      controller.dispose();
    });

    test('saves a configured address and updates state', () async {
      final InMemorySettingsRepository repository = InMemorySettingsRepository();
      final SettingsController controller = SettingsController(
        settingsRepository: repository,
        healthRepository: FakeHealthRepository(),
      );

      final bool saved = await controller.saveSettings(
        const AppSettings(host: '10.0.0.5', port: 5000),
      );

      expect(saved, isTrue);
      expect(controller.settings.host, '10.0.0.5');
      expect(repository.value.host, '10.0.0.5');
      controller.dispose();
    });

    test('testConnection exposes connected state', () async {
      final FakeHealthRepository health = FakeHealthRepository(
        result: const BackendConnection(
          status: BackendStatus.connected,
          message: 'Server is responding.',
          latency: Duration(milliseconds: 42),
        ),
      );
      final SettingsController controller = SettingsController(
        settingsRepository: InMemorySettingsRepository(),
        healthRepository: health,
      );

      await controller.testConnection(
        const AppSettings(host: '192.168.1.10'),
      );

      expect(controller.connection.status, BackendStatus.connected);
      expect(controller.connection.isConnected, isTrue);
      expect(health.lastChecked?.host, '192.168.1.10');
      controller.dispose();
    });

    test('testConnection exposes unreachable state', () async {
      final SettingsController controller = SettingsController(
        settingsRepository: InMemorySettingsRepository(),
        healthRepository: FakeHealthRepository(
          result: const BackendConnection(
            status: BackendStatus.unreachable,
            message: 'Could not reach the server.',
          ),
        ),
      );

      await controller.testConnection(
        const AppSettings(host: '192.168.1.99'),
      );

      expect(controller.connection.status, BackendStatus.unreachable);
      controller.dispose();
    });

    test('notifies listeners on load', () async {
      final SettingsController controller = SettingsController(
        settingsRepository: InMemorySettingsRepository(),
        healthRepository: FakeHealthRepository(),
      );

      int notifications = 0;
      controller.addListener(() => notifications++);
      await controller.load();

      expect(notifications, greaterThan(0));
      controller.dispose();
    });
  });
}
