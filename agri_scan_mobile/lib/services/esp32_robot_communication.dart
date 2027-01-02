import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import 'package:agri_scan_mobile/models/prediction_response.dart';
import 'package:agri_scan_mobile/services/robot_communication_interface.dart';

/// Flutter-facing robot communication adapter for real ESP32 hardware.
///
/// Communicates directly with the ESP32 over HTTP REST on the local Wi-Fi
/// network. The ESP32 owns autonomous operation; Flutter is strictly
/// supervisory and only issues start/stop requests and reads status.
///
/// The adapter does NOT own autonomous operation. The ESP32 controller
/// continues autonomous inspection independently of Flutter connectivity
/// and communication-adapter disposal.
///
/// Adapter disposal closes adapter-owned resources but does NOT stop the
/// controller. Controller shutdown is a separate, explicit lifecycle
/// operation performed on the controller itself (via stopAutonomousMode).
class Esp32RobotCommunication implements RobotCommunicationInterface {
  /// The base URL of the ESP32, e.g. `http://192.168.1.42`.
  ///
  /// Must be configured before [connect] is called. The address is the
  /// ESP32's local IP on the same Wi-Fi network as the Flutter device.
  /// Do not hardcode production IP addresses; configure at runtime.
  final String baseUrl;

  /// HTTP timeout for all requests to the ESP32.
  final Duration timeout;

  /// Whether this adapter has been disposed.
  ///
  /// After disposal, all adapter methods throw [StateError].
  bool _isDisposed = false;

  /// Current connection state as observed from the ESP32.
  String _connectionStatus = 'disconnected';

  /// Whether autonomous mode is active on the ESP32.
  bool _isAutonomous = false;

  /// The HTTP client used for REST requests.
  final http.Client _client;

  /// Timer for periodic telemetry polling.
  Timer? _telemetryTimer;

  /// Completer for the current connection attempt, used to avoid
  /// overlapping connect() calls.
  Completer<void>? _connectionCompleter;

  /// Timer for bounded reconnection after network loss.
  Timer? _reconnectTimer;

  /// Number of reconnection attempts already made.
  int _reconnectAttempts = 0;

  /// Maximum number of reconnection attempts before giving up.
  static const int _maxReconnectAttempts = 5;

  /// Delay between reconnection attempts.
  static const Duration _reconnectDelay = Duration(seconds: 3);

  /// Creates an ESP32 communication adapter.
  ///
  /// [baseUrl] is the ESP32's local HTTP address, e.g.
  /// `http://192.168.1.42`. It must be configured before calling [connect].
  /// [timeout] controls how long the adapter waits for ESP32 responses.
  /// [client] is an optional HTTP client for dependency injection in tests.
  Esp32RobotCommunication({
    required this.baseUrl,
    this.timeout = const Duration(seconds: 5),
    http.Client? client,
  }) : _client = client ?? http.Client();

  // -------------------------------------------------------------------------
  // Communication lifecycle (adapter-owned)
  // -------------------------------------------------------------------------

  @override
  Future<void> connect() async {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }

    // Avoid overlapping connect() calls.
    if (_connectionCompleter != null) {
      return _connectionCompleter!.future;
    }

    // Stop any pending reconnection timer.
    _reconnectTimer?.cancel();
    _reconnectTimer = null;
    _reconnectAttempts = 0;

    _connectionCompleter = Completer<void>();

    try {
      // Mark connecting state before attempting connection.
      _connectionStatus = 'connecting';

      await _fetchStatus();
      _connectionCompleter?.complete();
    } on Exception catch (e) {
      _connectionCompleter?.completeError(RobotCommunicationError('Failed to connect to controller: $e'));
      throw RobotCommunicationError('Failed to connect to controller: $e');
    } finally {
      _connectionCompleter = null;
    }
  }

  @override
  Future<void> disconnect() async {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }

    // Stop telemetry polling.
    _telemetryTimer?.cancel();
    _telemetryTimer = null;

    // Stop any pending reconnection timer.
    _reconnectTimer?.cancel();
    _reconnectTimer = null;
    _reconnectAttempts = 0;

    _connectionStatus = 'disconnected';
    _isAutonomous = false;
  }

  @override
  Future<bool> isConnected() async {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }
    return _connectionStatus == 'connected';
  }

  // -------------------------------------------------------------------------
  // Supervisory commands (delegated to ESP32 via HTTP)
  // -------------------------------------------------------------------------

  @override
  Future<void> startAutonomousMode() async {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }

    final response = await _post('/api/v1/robot/autonomy/start');

    if (response.statusCode >= 200 && response.statusCode < 300) {
      _isAutonomous = true;
    } else {
      throw RobotCommunicationError(
        'Start autonomous mode failed with status ${response.statusCode}',
      );
    }
  }

  @override
  Future<void> stopAutonomousMode() async {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }

    final response = await _post('/api/v1/robot/autonomy/stop');

    if (response.statusCode >= 200 && response.statusCode < 300) {
      _isAutonomous = false;
    } else {
      throw RobotCommunicationError(
        'Stop autonomous mode failed with status ${response.statusCode}',
      );
    }
  }

  /// Requests an emergency stop from the ESP-12E controller.
  ///
  /// The controller must stop both motors and the pump, and maintain
  /// the emergency-stop latch until an explicit safe reset. Flutter
  /// cannot guarantee a physical stop without controller confirmation.
  @override
  Future<void> emergencyStop() async {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }

    final response = await _post('/api/v1/robot/emergency-stop');

    if (response.statusCode >= 200 && response.statusCode < 300) {
      final decoded = jsonDecode(response.body) as Map<String, dynamic>;
      _isAutonomous = decoded['autonomousMode'] as bool? ?? false;
    } else {
      throw RobotCommunicationError(
        'Emergency stop failed with status ${response.statusCode}',
      );
    }
  }

  @override
  Future<InspectionResult> requestInspection() async {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }

    final response = await _post('/api/v1/inspection/start');

    if (response.statusCode >= 200 && response.statusCode < 300) {
      final decoded = jsonDecode(response.body) as Map<String, dynamic>;
      return InspectionResult(
        accepted: decoded['accepted'] as bool? ?? false,
        inspectionId: decoded['inspection_id'] as int?,
        state: decoded['state'] as String? ?? 'unknown',
        message: decoded['message'] as String? ?? '',
      );
    } else {
      final decoded = jsonDecode(response.body) as Map<String, dynamic>?;
      return InspectionResult(
        accepted: false,
        inspectionId: 0,
        state: 'failed',
        message: decoded?['message'] ?? 'Inspection request failed with status ${response.statusCode}',
      );
    }
  }

  @override
  Future<InspectionStatus> getInspectionStatus() async {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }

    final response = await _get('/api/v1/inspection/status');

    if (response.statusCode >= 200 && response.statusCode < 300) {
      final decoded = jsonDecode(response.body) as Map<String, dynamic>;

      PredictionResponse? prediction;
      if (decoded['label'] != null) {
        prediction = PredictionResponse(
          label: decoded['label'] as String?,
          confidence: decoded['confidence'] as double?,
          provider: decoded['provider'] as String?,
          isUncertain: decoded['is_uncertain'] as bool?,
        );
      }

      return InspectionStatus(
        inspectionId: decoded['inspection_id'] as int? ?? 0,
        state: decoded['state'] as String? ?? 'unknown',
        active: decoded['active'] as bool? ?? false,
        prediction: prediction,
      );
    } else {
      throw InspectionError(
        'Inspection status request failed with status ${response.statusCode}',
      );
    }
  }

  @override
  Future<SprayingStatus> getSprayingStatus() async {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }

    try {
      final response = await _get('/api/v1/spraying/status');

      if (response.statusCode >= 200 && response.statusCode < 300) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;

        return SprayingStatus(
          authorizationStatus: decoded['authorization_status'] as String? ?? 'pending',
          pumpState: decoded['pump_state'] as String?,
          sprayingProgress: decoded['spraying_progress'] as String?,
          completionStatus: decoded['completion_status'] as String?,
          errorMessage: decoded['error_message'] as String?,
          timestamp: _parseTimestamp(decoded['timestamp']),
        );
      } else {
        throw RobotCommunicationError(
          'Spraying status request failed with status ${response.statusCode}',
        );
      }
    } catch (e) {
      if (e is TimeoutException) {
        throw CommandTimeoutError('Spraying status request failed: timeout');
      } else if (e is SocketException) {
        throw RobotCommunicationError('Spraying status request failed: connection refused');
      } else if (e is http.ClientException) {
        throw RobotCommunicationError('Spraying status request failed: client error');
      } else if (e is FormatException) {
        throw RobotCommunicationError('Spraying status request failed: invalid response format');
      } else {
        throw RobotCommunicationError('Spraying status request failed: unexpected error: $e');
      }
    }
  }

  @override
  Future<PumpResponse> stopSpraying() async {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }

    try {
      final response = await _post('/api/v1/spraying/stop');

      if (response.statusCode >= 200 && response.statusCode < 300) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;

        return PumpResponse(
          action: decoded['action'] as String? ?? 'stop',
          pumpState: decoded['pump_state'] as String? ?? 'off',
          timestamp: _parseTimestamp(decoded['timestamp']),
        );
      } else {
        throw RobotCommunicationError(
          'Spraying stop request failed with status ${response.statusCode}',
        );
      }
    } catch (e) {
      if (e is TimeoutException) {
        throw CommandTimeoutError('Spraying stop request failed: timeout');
      } else if (e is SocketException) {
        throw RobotCommunicationError('Spraying stop request failed: connection refused');
      } else if (e is http.ClientException) {
        throw RobotCommunicationError('Spraying stop request failed: client error');
      } else if (e is FormatException) {
        throw RobotCommunicationError('Spraying stop request failed: invalid response format');
      } else {
        throw RobotCommunicationError('Spraying stop request failed: unexpected error: $e');
      }
    }
  }

  @override
  Future<CommandResponse> sendMovementCommand(MovementDirection direction) {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }

    // Movement commands are POST /api/v1/robot/movement/{direction}
    final path = '/api/v1/robot/movement/${direction.name}';
    return _sendMovementCommand(path, direction);
  }

  Future<CommandResponse> _sendMovementCommand(
    String path,
    MovementDirection direction,
  ) async {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }

    try {
      final response = await _post(path);

      if (response.statusCode >= 200 && response.statusCode < 300) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;

        final statusValue = decoded['status'];
        final acceptedBool = decoded['accepted'] as bool?;
        final status =
            statusValue is String
                ? statusValue
                : acceptedBool == true
                    ? 'accepted'
                    : 'rejected';
        final robotStatus =
            decoded['robotStatus'] as String?
                ?? decoded['state'] as String?
                ?? 'error';
        final timestampValue = decoded['timestamp'];
        final timestamp = timestampValue is String
            ? timestampValue
            : timestampValue == null
                ? null
                : timestampValue.toString();

        return CommandResponse(
          command: direction,
          status: status,
          robotStatus: robotStatus,
          timestamp: timestamp ?? DateTime.now().toIso8601String(),
        );
      } else {
        throw RobotCommunicationError(
          'Movement command rejected with status ${response.statusCode}',
        );
      }
    } on SocketException {
      throw RobotCommunicationError('Movement command failed: connection refused');
    } on TimeoutException {
      throw CommandTimeoutError('Movement command failed: timeout');
    } on http.ClientException {
      throw RobotCommunicationError('Movement command failed: client error');
    } on FormatException {
      throw RobotCommunicationError('Movement command failed: invalid response format');
    } on Exception catch (e) {
      throw RobotCommunicationError('Movement command failed: unexpected error: $e');
    }
  }

  // -------------------------------------------------------------------------
  // Stream subscriptions (delegated to ESP32 via HTTP polling)
  // -------------------------------------------------------------------------

  @override
  Stream<RobotTelemetry> subscribeToTelemetry() {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }

    return _telemetryStream();
  }

  @override
  Stream<DiseaseEvent> subscribeToDiseaseEvents() {
    if (_isDisposed) {
      throw RobotCommunicationError('Communication adapter has been disposed.');
    }

    // Disease events are a Phase 6 feature. The adapter must not
    // fabricate disease events for Phase 3.
    throw RobotCommunicationError(
      'Disease events are not implemented in Phase 3. '
      'Disease event reporting is deferred to Phase 6.',
    );
  }

  // -------------------------------------------------------------------------
  // Adapter disposal
  // -------------------------------------------------------------------------

  @override
  void dispose() {
    _isDisposed = true;
    _telemetryTimer?.cancel();
    _telemetryTimer = null;
    _reconnectTimer?.cancel();
    _reconnectTimer = null;
    _reconnectAttempts = 0;
    _connectionCompleter = null;
    _client.close();
  }

  // -------------------------------------------------------------------------
  // Private implementation
  // -------------------------------------------------------------------------

  Stream<RobotTelemetry> _telemetryStream() async* {
    // Yield the initial telemetry immediately.
    yield _buildTelemetry();

    // Poll the ESP32 status endpoint at regular intervals.
    await for (final _ in Stream.periodic(timeout)) {
      if (_isDisposed) {
        return;
      }
      try {
        await _fetchStatus();
      } on Object {
        // Telemetry poll failure is not fatal; keep the last known state
        // and continue emitting. The connection status reflects the last
        // known state (which may be stale).
      }
      yield _buildTelemetry();
    }
  }

  /// Fetches the current status from the ESP32 and updates local state.
  ///
  /// Throws [RobotCommunicationError] if the request fails.
  /// Callers should catch and treat the last known state as still valid.
  Future<void> _fetchStatus() async {
    try {
      final response = await _get('/api/v1/robot/status');

      if (response.statusCode >= 200 && response.statusCode < 300) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;

        _connectionStatus = 'connected';
        _isAutonomous = decoded['autonomousMode'] as bool? ?? false;

        // Connection restored - stop any pending reconnection.
        _reconnectTimer?.cancel();
        _reconnectTimer = null;
        _reconnectAttempts = 0;
      } else {
        throw RobotCommunicationError(
          'Status request failed with status ${response.statusCode}',
        );
      }
    } on SocketException {
      _connectionStatus = 'error';
      _scheduleReconnect();
      throw RobotCommunicationError('Status request failed: connection refused');
    } on TimeoutException {
      _connectionStatus = 'error';
      _scheduleReconnect();
      throw CommandTimeoutError('Status request failed: timeout');
    } on http.ClientException {
      _connectionStatus = 'error';
      _scheduleReconnect();
      throw RobotCommunicationError('Status request failed: client error');
    } on Exception {
      _connectionStatus = 'error';
      _scheduleReconnect();
      throw RobotCommunicationError('Status request failed: unexpected error');
    }
  }

  /// Sends a POST request to the ESP32 and returns the response.
  Future<http.Response> _post(String path) async {
    final uri = Uri.parse('$baseUrl$path');
    return _client.post(uri).timeout(timeout, onTimeout: () {
      throw TimeoutException('Request to $uri timed out');
    });
  }

  /// Sends a GET request to the ESP32 and returns the response.
  Future<http.Response> _get(String path) async {
    final uri = Uri.parse('$baseUrl$path');
    return _client.get(uri).timeout(timeout, onTimeout: () {
      throw TimeoutException('Request to $uri timed out');
    });
  }

  /// Parses a timestamp value that may be a String or int into a String.
  ///
  /// Returns the current ISO 8601 timestamp if the value is null or unparseable.
  String _parseTimestamp(dynamic value) {
    if (value == null) return DateTime.now().toIso8601String();
    if (value is String) return value;
    return value.toString();
  }

  /// Schedules a reconnection attempt after network loss.
  ///
  /// Uses bounded retries with a fixed delay. Does not reconnect after
  /// intentional disconnect or disposal.
  void _scheduleReconnect() {
    if (_isDisposed || _connectionStatus != 'error') {
      return;
    }

    if (_reconnectAttempts >= _maxReconnectAttempts) {
      return;
    }

    _reconnectTimer?.cancel();
    _reconnectTimer = Timer(_reconnectDelay, () {
      if (_isDisposed) {
        return;
      }
      _reconnect();
    });
  }

  /// Attempts to reconnect to the ESP32.
  ///
  /// On success, resumes normal telemetry polling.
  /// On failure, schedules another retry if attempts remain.
  Future<void> _reconnect() async {
    if (_isDisposed) {
      return;
    }

    _reconnectAttempts++;

    try {
      await _fetchStatus();
      // Reconnection succeeded - state already set to 'connected' by _fetchStatus.
    } on Exception {
      if (_reconnectAttempts < _maxReconnectAttempts) {
        _scheduleReconnect();
      }
      // If max attempts reached, leave connection in 'error' state.
    }
  }

  /// Builds a [RobotTelemetry] from the current controller state.
  ///
  /// Fields that the ESP32 does not report in Phase 3 (battery, pump,
  /// motors, inspection location) are left null. Do not fabricate values.
  RobotTelemetry _buildTelemetry() {
    return RobotTelemetry(
      connectionStatus: _connectionStatus,
      robotStatus: _isAutonomous ? 'moving' : 'idle',
      batteryLevel: null,
      pumpState: null,
      leftMotorActive: null,
      rightMotorActive: null,
      lastInspectionLocation: '',
      lastPrediction: null,
      lastDiseaseEvent: null,
      autonomousMode: _isAutonomous,
      movementDirection: null,
      timestamp: DateTime.now().toIso8601String(),
    );
  }
}
