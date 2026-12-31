import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;
import 'package:agri_scan_mobile/models/prediction_response.dart';

/// Result of an API call, either successful data or an error.
abstract class ApiResult<T> {
  const ApiResult();
}

/// Successful API result carrying parsed data.
class ApiSuccess<T> extends ApiResult<T> {
  final T data;
  const ApiSuccess(this.data);
}

/// Failed API result carrying an error message.
class ApiFailure<T> extends ApiResult<T> {
  final String message;
  const ApiFailure(this.message);
}

/// AgriScan API service wrapper for the Flask backend.
///
/// Provides health checks and image prediction via multipart upload.
/// The backend base URL is configurable at construction time and defaults
/// to `http://10.0.2.2:5000` (Android emulator localhost).
///
/// No mock or fabricated responses are produced. All results come from
/// the actual API or are reported as failures.
class ApiService {
  static const Duration _defaultTimeout = Duration(seconds: 30);

  final String baseUrl;
  final http.Client _client;
  final Duration timeout;

  /// Creates an [ApiService] with the given [baseUrl].
  ///
  /// If [baseUrl] is omitted, defaults to `http://10.0.2.2:5000`.
  ApiService({
    String? baseUrl,
    http.Client? client,
    Duration? timeout,
  })  : baseUrl = baseUrl ?? 'http://10.0.2.2:5000',
        _client = client ?? http.Client(),
        timeout = timeout ?? _defaultTimeout;

  /// Checks the backend health via `GET /api/health`.
  ///
  /// Returns [ApiSuccess] with the raw response body on success,
  /// or [ApiFailure] with a descriptive error message on failure.
  Future<ApiResult<String>> checkHealth() async {
    final uri = Uri.parse('$baseUrl/api/health');

    try {
      final response = await _client
          .get(uri)
          .timeout(timeout, onTimeout: () {
        throw TimeoutException('Health check timed out');
      });

      if (response.statusCode >= 200 && response.statusCode < 300) {
        return ApiSuccess(response.body);
      } else {
        return ApiFailure(
          'Health check failed with status ${response.statusCode}',
        );
      }
    } on TimeoutException {
      return ApiFailure('Health check timed out.');
    } on http.ClientException {
      return ApiFailure('HTTP client error during health check.');
    } on SocketException {
      return ApiFailure('Cannot connect to backend. Check the URL and network.');
    } catch (e) {
      return ApiFailure('Unexpected error during health check: $e');
    }
  }

  /// Sends an image file to `POST /api/predict` using multipart field `image`.
  ///
  /// Returns [ApiSuccess] with a parsed [PredictionResponse] on success,
  /// or [ApiFailure] with a descriptive error message on failure.
  Future<ApiResult<PredictionResponse>> predictImage(File imageFile) async {
    final uri = Uri.parse('$baseUrl/api/predict');

    try {
      final request = http.MultipartRequest('POST', uri)
        ..files.add(await http.MultipartFile.fromPath('image', imageFile.path));

      final streamedResponse = await request.send().timeout(timeout, onTimeout: () {
        throw TimeoutException('Prediction request timed out');
      });

      final response = await http.Response.fromStream(streamedResponse);

      if (response.statusCode >= 200 && response.statusCode < 300) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>?;
        final prediction = PredictionResponse.fromJson(decoded);

        if (prediction == null) {
          return ApiFailure('Invalid prediction response format.');
        }

        return ApiSuccess(prediction);
      } else {
        return ApiFailure(
          'Prediction failed with status ${response.statusCode}',
        );
      }
    } on TimeoutException {
      return ApiFailure('Prediction request timed out.');
    } on http.ClientException {
      return ApiFailure('HTTP client error during prediction.');
    } on SocketException {
      return ApiFailure(
        'Cannot connect to backend. Check the URL and network.',
      );
    } on FormatException {
      return ApiFailure('Invalid response format from backend.');
    } catch (e) {
      return ApiFailure('Unexpected error during prediction: $e');
    }
  }

  /// Closes the underlying HTTP client.
  void dispose() {
    _client.close();
  }
}
