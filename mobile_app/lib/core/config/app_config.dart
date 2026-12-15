import 'package:flutter/foundation.dart';

/// Static application configuration.
///
/// Everything here is a compile-time constant. Connection details deliberately
/// are **not** part of this file: the Flask backend runs on each teammate's own
/// laptop, so the server address is user-configurable and persisted at runtime
/// (see `AppSettings` / `SettingsRepository`). No LAN IP or `localhost` is
/// hardcoded anywhere in the app.
abstract final class AppConfig {
  static const String appName = 'AgriScan';
  static const String appTagline = 'Plant disease detection for smallholder farms';

  /// Keep in sync with the `version:` field in `pubspec.yaml`.
  static const String appVersion = '1.0.0';
  static const String buildNumber = '1';

  /// Flask listens on 5000 by default for this project.
  static const int defaultServerPort = 5000;

  /// Endpoints exposed by the Python backend under `ai-service/`.
  static const String healthPath = '/api/health';
  static const String predictPath = '/api/predict';

  /// Short timeout: a health check should fail fast with a clear message.
  static const Duration healthCheckTimeout = Duration(seconds: 6);

  /// Longer timeout for uploads/predictions once the backend supports them.
  static const Duration requestTimeout = Duration(seconds: 20);

  static const String buildMode = kReleaseMode
      ? 'release'
      : kProfileMode
          ? 'profile'
          : 'debug';

  static String get displayVersion => '$appVersion+$buildNumber';
}
