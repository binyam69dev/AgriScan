import '../../core/network/api_client.dart';
import '../models/app_settings.dart';
import '../models/backend_connection.dart';
import '../services/backend_health_service.dart';

/// Connectivity contract consumed by the UI.
abstract interface class HealthRepository {
  Future<BackendConnection> check(AppSettings settings);
}

/// Live implementation: performs a real HTTP request against Flask.
class ApiHealthRepository implements HealthRepository {
  ApiHealthRepository({ApiClient? client})
      : _service = BackendHealthService(client ?? ApiClient());

  final BackendHealthService _service;

  @override
  Future<BackendConnection> check(AppSettings settings) =>
      _service.check(settings);
}

/// Offline implementation used for demos and widget tests.
///
/// It never performs network I/O, so the UI can be exercised without a running
/// backend. Callers must label the result as simulated.
class MockHealthRepository implements HealthRepository {
  const MockHealthRepository({this.delay = const Duration(milliseconds: 900)});

  final Duration delay;

  @override
  Future<BackendConnection> check(AppSettings settings) async {
    await Future<void>.delayed(delay);
    if (!settings.isConfigured) {
      return const BackendConnection(
        status: BackendStatus.unreachable,
        message: 'Enter a server address first.',
      );
    }
    return BackendConnection(
      status: BackendStatus.connected,
      message: 'Simulated response — no backend was contacted.',
      latency: delay,
      checkedAt: DateTime.now(),
    );
  }
}
