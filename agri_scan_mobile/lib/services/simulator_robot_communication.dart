import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:agri_scan_mobile/models/prediction_response.dart';
import 'package:agri_scan_mobile/services/robot_communication_interface.dart';

class RobotCommunicationError implements Exception {
  final String message;
  RobotCommunicationError(this.message);
  @override
  String toString() => 'RobotCommunicationError: $message';
}

class RobotNotConnectedError extends RobotCommunicationError {
  RobotNotConnectedError([String? message]) : super(message ?? 'Robot is not connected.');
}

class CommandRejectedError extends RobotCommunicationError {
  CommandRejectedError([String? message]) : super(message ?? 'Command was rejected by the robot.');
}

class CommandTimeoutError extends RobotCommunicationError {
  CommandTimeoutError([String? message]) : super(message ?? 'Command timed out.');
}

class StreamFailureError extends RobotCommunicationError {
  StreamFailureError([String? message]) : super(message ?? 'Telemetry or disease-event stream failed.');
}

class ImageCaptureError extends RobotCommunicationError {
  ImageCaptureError([String? message]) : super(message ?? 'Image capture failed.');
}

class _SimulatorTimeouts {
  static const Duration connectionDelay = Duration(seconds: 10);
  static const Duration imageCaptureTimeout = Duration(seconds: 10);
  static const Duration commandTimeout = Duration(seconds: 5);
  static const Duration reconnectionInterval = Duration(seconds: 5);
  static const int maxReconnectionAttempts = 3;
}

const String _testFixtureAsset = 'assets/images/simulator_fixture.png';

enum _ConnectionState {
  disconnected,
  connecting,
  connected,
  error,
}

class SimulatorRobotCommunication implements RobotCommunicationInterface {
  _ConnectionState _state = _ConnectionState.disconnected;
  int _connectionAttempt = 0;
  StreamController<RobotTelemetry>? _telemetryController;
  Timer? _telemetryTimer;
  Timer? _connectionTimer;
  Completer<void>? _connectionCompleter;
  MovementDirection? _currentDirection;

  @override
  Future<void> connect() async {
    if (_state == _ConnectionState.connected) return;
    if (_state == _ConnectionState.connecting) return;

    final int attempt = ++_connectionAttempt;
    _state = _ConnectionState.connecting;
    _connectionTimer?.cancel();
    _connectionCompleter?.complete();

    _connectionCompleter = Completer<void>();
    _connectionTimer = Timer(_SimulatorTimeouts.connectionDelay, () {
      _connectionTimer = null;
      if (attempt == _connectionAttempt && _state == _ConnectionState.connecting) {
        _state = _ConnectionState.connected;
        _startTelemetryTimer();
      }
      _connectionCompleter?.complete();
      _connectionCompleter = null;
    });

    await _connectionCompleter!.future;
  }

  @override
  Future<void> disconnect() async {
    _connectionTimer?.cancel();
    _connectionTimer = null;
    _connectionCompleter?.complete();
    _connectionCompleter = null;
    ++_connectionAttempt;
    _state = _ConnectionState.disconnected;
    _stopTelemetryTimer();
  }

  @override
  Future<bool> isConnected() async => _state == _ConnectionState.connected;

  @override
  Stream<RobotTelemetry> subscribeToTelemetry() {
    _telemetryController ??= StreamController<RobotTelemetry>.broadcast();
    if (_state == _ConnectionState.connected && _telemetryTimer == null) {
      _startTelemetryTimer();
    }
    return _telemetryController!.stream;
  }

  @override
  Future<CommandResponse> sendMovementCommand(MovementDirection direction) async {
    if (_state != _ConnectionState.connected) {
      throw RobotNotConnectedError('Cannot send movement command: not connected.');
    }

    _currentDirection = direction;

    final String robotStatus =
        direction == MovementDirection.stop ? 'idle' : 'moving';

    return CommandResponse(
      command: direction,
      status: 'accepted',
      robotStatus: robotStatus,
      timestamp: DateTime.now().toIso8601String(),
    );
  }

  @override
  Future<ImageCaptureResult> requestCameraCapture() async {
    if (_state != _ConnectionState.connected) {
      throw RobotNotConnectedError('Cannot capture image: not connected.');
    }

    final int attempt = ++_connectionAttempt;

    try {
      await Future.delayed(_SimulatorTimeouts.imageCaptureTimeout);

      if (attempt != _connectionAttempt) {
        throw ImageCaptureError('Capture was invalidated by disconnect.');
      }

      final ByteData fixtureData = await rootBundle.load(_testFixtureAsset);
      if (fixtureData.lengthInBytes == 0) {
        throw ImageCaptureError('Test fixture image is empty: $_testFixtureAsset');
      }

      final bytes = fixtureData.buffer.asUint8List();
      final base64Data = base64Encode(bytes);

      return ImageCaptureResult(
        imageId: 'capture_${DateTime.now().millisecondsSinceEpoch}',
        imageData: base64Data,
        timestamp: DateTime.now().toIso8601String(),
        location: 'Location_1',
      );
    } on ImageCaptureError {
      rethrow;
    } on RobotNotConnectedError {
      rethrow;
    } catch (e) {
      throw ImageCaptureError('Image capture failed: $e');
    }
  }

  @override
  Future<PumpResponse> requestPumpControl(bool on) async {
    if (_state != _ConnectionState.connected) {
      throw RobotNotConnectedError('Cannot control pump: not connected.');
    }
    throw CommandRejectedError('Pump control is not implemented in Phase S3.');
  }

  @override
  Stream<DiseaseEvent> subscribeToDiseaseEvents() => Stream<DiseaseEvent>.empty();

  void _startTelemetryTimer() {
    if (_telemetryTimer != null) return;
    _telemetryTimer = Timer.periodic(
      _SimulatorTimeouts.imageCaptureTimeout,
      (_) => _emitTelemetry(),
    );
  }

  void _stopTelemetryTimer() {
    _telemetryTimer?.cancel();
    _telemetryTimer = null;
  }

  void _emitTelemetry() {
    if (_telemetryController?.isClosed == false) {
      _telemetryController?.add(_generateTelemetry());
    }
  }

  RobotTelemetry _generateTelemetry() {
    final bool leftActive = _currentDirection == MovementDirection.left ||
        _currentDirection == MovementDirection.forward;
    final bool rightActive = _currentDirection == MovementDirection.right ||
        _currentDirection == MovementDirection.forward;
    final String robotStatus = _currentDirection == null ||
        _currentDirection == MovementDirection.stop
        ? 'idle'
        : 'moving';

    return RobotTelemetry(
      connectionStatus: 'connected',
      robotStatus: robotStatus,
      batteryLevel: 85.0,
      pumpState: 'off',
      leftMotorActive: leftActive,
      rightMotorActive: rightActive,
      lastInspectionLocation: 'Location_1',
      lastPrediction: null,
      lastDiseaseEvent: null,
      timestamp: DateTime.now().toIso8601String(),
    );
  }
}