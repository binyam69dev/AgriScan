import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import '../config/app_config.dart';
import 'api_exception.dart';

/// Thin, testable wrapper around `package:http`.
///
/// Responsibilities:
/// * build GET/POST calls against a caller-supplied [Uri]
/// * enforce timeouts
/// * decode JSON objects
/// * convert every failure into an [ApiException] with a friendly message
///
/// It intentionally knows nothing about AgriScan's domain models — mapping to
/// models happens in the repository/service layer.
class ApiClient {
  ApiClient({http.Client? httpClient, Duration? timeout})
      : _httpClient = httpClient ?? http.Client(),
        _defaultTimeout = timeout ?? AppConfig.requestTimeout;

  final http.Client _httpClient;
  final Duration _defaultTimeout;

  /// Performs `GET [uri]` and returns the decoded JSON object.
  Future<Map<String, dynamic>> getJson(Uri uri, {Duration? timeout}) async {
    final Duration effectiveTimeout = timeout ?? _defaultTimeout;
    try {
      final http.Response response = await _httpClient.get(
        uri,
        headers: const <String, String>{'Accept': 'application/json'},
      ).timeout(effectiveTimeout);

      return _decode(response);
    } on TimeoutException {
      throw ApiException(
        'The server did not respond within '
        '${effectiveTimeout.inSeconds}s. Check that Flask is running and that '
        'the phone and laptop are on the same Wi-Fi network.',
      );
    } on SocketException catch (error) {
      throw ApiException(
        'Could not reach ${uri.host}:${uri.port}. '
        'Verify the IP address and that the backend is running.',
        details: error.message,
      );
    } on http.ClientException catch (error) {
      throw ApiException(
        'The connection was interrupted.',
        details: error.message,
      );
    } on HandshakeException catch (error) {
      throw ApiException(
        'The secure connection could not be established. Disable HTTPS for a '
        'local development server.',
        details: error.message,
      );
    }
  }

  /// Performs a multipart POST with a single image field.
  ///
  /// Reserved for the future `POST /api/predict` endpoint. It is not wired into
  /// the UI yet — the prediction flow still uses mocked data.
  Future<Map<String, dynamic>> postImage(
    Uri uri, {
    required String fieldName,
    required List<int> bytes,
    required String filename,
    Map<String, String> fields = const <String, String>{},
    Duration? timeout,
  }) async {
    final Duration effectiveTimeout = timeout ?? _defaultTimeout;
    try {
      final http.MultipartRequest request = http.MultipartRequest('POST', uri)
        ..fields.addAll(fields)
        ..files.add(
          http.MultipartFile.fromBytes(fieldName, bytes, filename: filename),
        );
      final http.StreamedResponse streamed =
          await _httpClient.send(request).timeout(effectiveTimeout);
      final http.Response response =
          await http.Response.fromStream(streamed).timeout(effectiveTimeout);
      return _decode(response);
    } on TimeoutException {
      throw const ApiException(
        'The upload timed out. Check the server address and try again.',
      );
    } on SocketException catch (error) {
      throw ApiException(
        'Could not reach ${uri.host}:${uri.port}.',
        details: error.message,
      );
    } on http.ClientException catch (error) {
      throw ApiException('The upload was interrupted.', details: error.message);
    }
  }

  Map<String, dynamic> _decode(http.Response response) {
    final int code = response.statusCode;
    if (code < 200 || code >= 300) {
      throw ApiException(
        _messageForStatus(code),
        statusCode: code,
        details: response.reasonPhrase,
      );
    }

    final String body = response.body.trim();
    if (body.isEmpty) {
      return const <String, dynamic>{};
    }

    final Object? decoded;
    try {
      decoded = jsonDecode(body);
    } on FormatException catch (error) {
      throw ApiException(
        'The server responded with invalid JSON. Is this really the AgriScan '
        'backend?',
        details: error.message,
      );
    }

    if (decoded is Map<String, dynamic>) {
      return decoded;
    }
    throw const ApiException(
      'The server responded with an unexpected data shape.',
    );
  }

  String _messageForStatus(int code) {
    if (code == 401 || code == 403) {
      return 'The server rejected the request (error $code).';
    }
    if (code == 404) {
      return 'Endpoint not found (404). Check the server address and API path.';
    }
    if (code >= 500) {
      return 'The backend reported a server error ($code). Check the Flask log.';
    }
    return 'The server responded with an error ($code).';
  }

  void dispose() => _httpClient.close();
}
