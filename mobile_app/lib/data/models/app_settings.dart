import 'package:flutter/foundation.dart';

import '../../core/config/app_config.dart';
import '../../core/utils/validators.dart';

/// User-configurable connection details for the Flask backend.
///
/// This is the *only* place the application learns where the server lives.
/// There is deliberately no hardcoded default host: each teammate supplies the
/// IP address of the laptop running Flask on their own network.
@immutable
class AppSettings {
  const AppSettings({
    this.host = '',
    this.port = AppConfig.defaultServerPort,
    this.useHttps = false,
  });

  /// Bare host: an IPv4 address such as `192.168.1.10`, or a hostname.
  final String host;

  /// TCP port; Flask's development server uses 5000 by default.
  final int port;

  /// Off for local development (plain HTTP), on for a future HTTPS backend.
  final bool useHttps;

  bool get isConfigured => host.trim().isNotEmpty;

  String get scheme => useHttps ? 'https' : 'http';

  /// e.g. `http://192.168.1.10:5000`
  String get baseUrl =>
      isConfigured ? '$scheme://${normalizeHost(host)}:$port' : '';

  /// Builds an absolute [Uri] for a backend path such as `/api/health`.
  Uri uriFor(String path) {
    final String suffix = path.startsWith('/') ? path : '/$path';
    return Uri.parse('$baseUrl$suffix');
  }

  AppSettings copyWith({String? host, int? port, bool? useHttps}) {
    return AppSettings(
      host: host ?? this.host,
      port: port ?? this.port,
      useHttps: useHttps ?? this.useHttps,
    );
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) {
      return true;
    }
    return other is AppSettings &&
        other.host == host &&
        other.port == port &&
        other.useHttps == useHttps;
  }

  @override
  int get hashCode => Object.hash(host, port, useHttps);

  @override
  String toString() =>
      'AppSettings(host: $host, port: $port, useHttps: $useHttps)';
}
