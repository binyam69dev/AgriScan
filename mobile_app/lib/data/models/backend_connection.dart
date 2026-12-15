import 'package:flutter/foundation.dart';

/// Result of a backend connectivity check.
enum BackendStatus {
  /// Nothing has been attempted yet in this session.
  unknown,

  /// A request is in flight.
  checking,

  /// The backend answered successfully.
  connected,

  /// The backend could not be reached, or answered with an error.
  unreachable,
}

/// Immutable snapshot of the most recent health check.
@immutable
class BackendConnection {
  const BackendConnection({
    this.status = BackendStatus.unknown,
    this.message,
    this.latency,
    this.checkedAt,
  });

  final BackendStatus status;

  /// Friendly explanation shown under the status indicator.
  final String? message;

  /// Round-trip time of the health request.
  final Duration? latency;

  /// When the check finished.
  final DateTime? checkedAt;

  bool get isConnected => status == BackendStatus.connected;
  bool get isBusy => status == BackendStatus.checking;

  BackendConnection copyWith({
    BackendStatus? status,
    String? message,
    Duration? latency,
    DateTime? checkedAt,
  }) {
    return BackendConnection(
      status: status ?? this.status,
      message: message ?? this.message,
      latency: latency ?? this.latency,
      checkedAt: checkedAt ?? this.checkedAt,
    );
  }
}
