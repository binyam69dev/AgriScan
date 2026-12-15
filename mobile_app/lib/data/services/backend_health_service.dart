import '../../core/config/app_config.dart';
import '../../core/network/api_client.dart';
import '../../core/network/api_exception.dart';
import '../models/app_settings.dart';
import '../models/backend_connection.dart';

/// Talks to the Flask backend's health endpoint.
///
/// This is the seam where the real API lives. Repositories depend on this
/// service, never on `http` directly.
class BackendHealthService {
  const BackendHealthService(this._client);

  final ApiClient _client;

  Future<BackendConnection> check(AppSettings settings) async {
    if (!settings.isConfigured) {
      return const BackendConnection(
        status: BackendStatus.unreachable,
        message: 'No server address configured yet.',
      );
    }

    final Stopwatch stopwatch = Stopwatch()..start();
    try {
      final Map<String, dynamic> json = await _client.getJson(
        settings.uriFor(AppConfig.healthPath),
        timeout: AppConfig.healthCheckTimeout,
      );
      stopwatch.stop();

      final Object? reported = json['status'] ?? json['state'] ?? json['health'];
      final String detail =
          reported != null ? 'Server status: $reported.' : 'Server is responding.';

      return BackendConnection(
        status: BackendStatus.connected,
        message: detail,
        latency: stopwatch.elapsed,
        checkedAt: DateTime.now(),
      );
    } on ApiException catch (error) {
      stopwatch.stop();
      return BackendConnection(
        status: BackendStatus.unreachable,
        message: error.message,
        latency: stopwatch.elapsed,
        checkedAt: DateTime.now(),
      );
    }
  }
}
