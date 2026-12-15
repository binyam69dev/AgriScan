import 'package:flutter/foundation.dart';

import '../../data/models/app_settings.dart';
import '../../data/models/backend_connection.dart';
import '../../data/repositories/health_repository.dart';
import '../../data/repositories/settings_repository.dart';

/// Owns connection settings and the latest health-check result.
///
/// Deliberately small: it holds committed state only. Text-field editing lives
/// in the widget layer, which keeps this class easy to unit test.
class SettingsController extends ChangeNotifier {
  SettingsController({
    required this._settingsRepository,
    required this._healthRepository,
  });

  final SettingsRepository _settingsRepository;
  final HealthRepository _healthRepository;

  AppSettings _settings = const AppSettings();
  BackendConnection _connection = const BackendConnection();
  bool _isLoaded = false;
  bool _isSaving = false;
  bool _disposed = false;

  AppSettings get settings => _settings;
  BackendConnection get connection => _connection;
  bool get isLoaded => _isLoaded;
  bool get isSaving => _isSaving;

  /// Reads persisted settings; called once when the app starts.
  Future<void> load() async {
    try {
      _settings = await _settingsRepository.load();
    } on Exception {
      _settings = const AppSettings();
    }
    _isLoaded = true;
    _safeNotify();
  }

  /// Persists [settings]. Returns `true` when the write succeeded.
  Future<bool> saveSettings(AppSettings settings) async {
    if (!settings.isConfigured) {
      return false;
    }
    _isSaving = true;
    _safeNotify();
    try {
      await _settingsRepository.save(settings);
      _settings = settings;
      return true;
    } on Exception {
      return false;
    } finally {
      _isSaving = false;
      _safeNotify();
    }
  }

  /// Performs a health check against [settings] without persisting them, so a
  /// user can validate an address before saving it.
  Future<void> testConnection(AppSettings settings) async {
    _connection = BackendConnection(
      status: BackendStatus.checking,
      message: 'Contacting ${settings.baseUrl}…',
      checkedAt: DateTime.now(),
    );
    _safeNotify();

    final BackendConnection result = await _healthRepository.check(settings);
    _connection = result;
    _safeNotify();
  }

  /// Resets the visible connection result (used when the address changes).
  void clearConnectionResult() {
    if (_connection.status == BackendStatus.unknown) {
      return;
    }
    _connection = const BackendConnection();
    _safeNotify();
  }

  void _safeNotify() {
    if (!_disposed) {
      notifyListeners();
    }
  }

  @override
  void dispose() {
    _disposed = true;
    super.dispose();
  }
}
