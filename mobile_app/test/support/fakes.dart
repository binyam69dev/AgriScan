import 'package:agriscan/data/models/app_settings.dart';
import 'package:agriscan/data/models/backend_connection.dart';
import 'package:agriscan/data/repositories/health_repository.dart';
import 'package:agriscan/data/repositories/settings_repository.dart';

/// In-memory [SettingsRepository] so tests never touch platform channels.
class InMemorySettingsRepository implements SettingsRepository {
  InMemorySettingsRepository([this._settings = const AppSettings()]);

  AppSettings _settings;
  int saveCount = 0;

  AppSettings get value => _settings;

  @override
  Future<AppSettings> load() async => _settings;

  @override
  Future<void> save(AppSettings settings) async {
    _settings = settings;
    saveCount++;
  }

  @override
  Future<void> clear() async {
    _settings = const AppSettings();
  }
}

/// Deterministic [HealthRepository] for widget and controller tests.
class FakeHealthRepository implements HealthRepository {
  FakeHealthRepository({
    this.result = const BackendConnection(
      status: BackendStatus.connected,
      message: 'Server is responding.',
    ),
  });

  final BackendConnection result;
  AppSettings? lastChecked;

  @override
  Future<BackendConnection> check(AppSettings settings) async {
    lastChecked = settings;
    return result;
  }
}
