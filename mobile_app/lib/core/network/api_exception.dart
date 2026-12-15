/// A network failure that already carries a message suitable for the UI.
///
/// The API client translates low-level socket/timeout/format failures into this
/// type so that repositories and widgets never have to inspect `dart:io`
/// exceptions or leak stack traces to the user.
class ApiException implements Exception {
  const ApiException(this.message, {this.statusCode, this.details});

  /// Human readable, actionable description.
  final String message;

  /// HTTP status code when the server answered with an error.
  final int? statusCode;

  /// Optional technical detail, useful for logs/debugging only.
  final String? details;

  @override
  String toString() =>
      'ApiException(${statusCode ?? 'no status'}): $message${details == null ? '' : ' — $details'}';
}
