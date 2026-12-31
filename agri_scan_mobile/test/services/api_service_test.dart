import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:agri_scan_mobile/services/api_service.dart';

/// A mock HTTP client for testing checkHealth without network calls.
class MockHttpClient extends http.BaseClient {
  final Future<http.StreamedResponse> Function(http.BaseRequest request) handler;

  MockHttpClient({required this.handler});

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    return handler(request);
  }
}

http.StreamedResponse _mockResponse(String body, int statusCode) {
  return http.StreamedResponse(
    Stream.value(utf8.encode(body)),
    statusCode,
  );
}

void main() {
  group('ApiService', () {
    group('checkHealth', () {
      test('returns success on 200 response', () async {
        final client = MockHttpClient(
          handler: (request) async => _mockResponse('ok', 200),
        );

        final service = ApiService(baseUrl: 'http://test:5000', client: client);
        final result = await service.checkHealth();
        service.dispose();

        expect(result, isA<ApiSuccess<String>>());
        expect((result as ApiSuccess).data, 'ok');
      });

      test('returns failure on non-2xx response', () async {
        final client = MockHttpClient(
          handler: (request) async => _mockResponse('error', 500),
        );

        final service = ApiService(baseUrl: 'http://test:5000', client: client);
        final result = await service.checkHealth();
        service.dispose();

        expect(result, isA<ApiFailure>());
        expect((result as ApiFailure).message, contains('500'));
      });

      test('returns failure on socket exception', () async {
        final client = MockHttpClient(
          handler: (request) async {
            throw SocketException('Connection refused');
          },
        );

        final service = ApiService(baseUrl: 'http://test:5000', client: client);
        final result = await service.checkHealth();
        service.dispose();

        expect(result, isA<ApiFailure>());
        expect((result as ApiFailure).message, contains('Cannot connect'));
      });

      test('returns failure on timeout', () async {
        final client = MockHttpClient(
          handler: (request) async {
            throw TimeoutException('Request timed out');
          },
        );

        final service = ApiService(baseUrl: 'http://test:5000', client: client);
        final result = await service.checkHealth();
        service.dispose();

        expect(result, isA<ApiFailure>());
        expect((result as ApiFailure).message, contains('timed out'));
      });
    });

    group('predictImage', () {
      test('returns failure when file does not exist', () async {
        final service = ApiService(baseUrl: 'http://test:5000');
        final result = await service.predictImage(File('nonexistent_file.jpg'));
        service.dispose();

        expect(result, isA<ApiFailure>());
      });

      test('returns failure when backend is unreachable', () async {
        final service = ApiService(baseUrl: 'http://10.255.255.1:1');

        final dir = await Directory.systemTemp.createTemp('agri_scan_test');
        final imageFile = File('${dir.path}/test_image.jpg');
        await imageFile.writeAsBytes([1, 2, 3, 4, 5]);

        final result = await service.predictImage(imageFile);
        service.dispose();
        await imageFile.delete();
        await dir.delete(recursive: true);

        expect(result, isA<ApiFailure>());
      });
    });
  });
}
