import 'package:shared_preferences/shared_preferences.dart';

import '../../core/config/app_config.dart';
import '../models/app_settings.dart';

/// Persistence boundary for connection settings.
///
/// Keeping this an interface means the settings screen does not care whether
/// values come from `SharedPreferences`, a file, or an in-memory fake used by
/// tests.
abstract interface class SettingsRepository {
  Future<AppSettings> load();

  Future<void> save(AppSettings settings);

  Future<void> clear();
}

/// `SharedPreferences`-backed implementation used by the running app.
class SharedPreferencesSettingsRepository implements SettingsRepository {
  const SharedPreferencesSettingsRepository();

  static const String _keyHost = 'connection.host';
  static const String _keyPort = 'connection.port';
  static const String _keyUseHttps = 'connection.use_https';

  @override
  Future<AppSettings> load() async {
    final SharedPreferences prefs = await SharedPreferences.getInstance();
    return AppSettings(
      host: prefs.getString(_keyHost) ?? '',
      port: prefs.getInt(_keyPort) ?? AppConfig.defaultServerPort,
      useHttps: prefs.getBool(_keyUseHttps) ?? false,
    );
  }

  @override
  Future<void> save(AppSettings settings) async {
    final SharedPreferences prefs = await SharedPreferences.getInstance();
    await prefs.setString(_keyHost, settings.host.trim());
    await prefs.setInt(_keyPort, settings.port);
    await prefs.setBool(_keyUseHttps, settings.useHttps);
  }

  @override
  Future<void> clear() async {
    final SharedPreferences prefs = await SharedPreferences.getInstance();
    await prefs.remove(_keyHost);
    await prefs.remove(_keyPort);
    await prefs.remove(_keyUseHttps);
  }
}
