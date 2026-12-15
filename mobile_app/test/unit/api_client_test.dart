import 'package:agriscan/core/network/api_client.dart';
import 'package:agriscan/core/network/api_exception.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

ApiClient clientReturning(http.Response Function(http.Request) handler) {
  return ApiClient(httpClient: MockClient((http.Request request) async {
    return handler(request);
  }));
}

void main() {
  final Uri healthUri = Uri.parse('http://192.168.1.10:5000/api/health');

  test('decodes a JSON object response', () async {
    final ApiClient api = ApiClient(
      httpClient: MockClient((http.Request request) async {
        expect(request.headers['Accept'], 'application/json');
        return http.Response('{"status":"ok"}', 200);
      }),
    );

    final Map<String, dynamic> json = await api.getJson(healthUri);
    expect(json['status'], 'ok');
  });

  test('treats an empty 200 body as an empty object', () async {
    final ApiClient api = clientReturning((_) => http.Response('', 200));
    expect(await api.getJson(healthUri), isEmpty);
  });

  test('maps 404 to a helpful message', () async {
    final ApiClient api = clientReturning((_) => http.Response('missing', 404));

    await expectLater(
      api.getJson(healthUri),
      throwsA(
        isA<ApiException>()
            .having((ApiException e) => e.statusCode, 'statusCode', 404)
            .having((ApiException e) => e.message, 'message', contains('404')),
      ),
    );
  });

  test('maps 5xx to a server error message', () async {
    final ApiClient api = clientReturning((_) => http.Response('boom', 500));

    await expectLater(
      api.getJson(healthUri),
      throwsA(
        isA<ApiException>()
            .having((ApiException e) => e.message, 'message', contains('500')),
      ),
    );
  });

  test('rejects invalid JSON with a format message', () async {
    final ApiClient api =
        clientReturning((_) => http.Response('<html>nope</html>', 200));

    await expectLater(
      api.getJson(healthUri),
      throwsA(
        isA<ApiException>()
            .having((ApiException e) => e.message, 'message', contains('JSON')),
      ),
    );
  });

  test('rejects a JSON array response', () async {
    final ApiClient api = clientReturning((_) => http.Response('[1,2,3]', 200));

    await expectLater(
      api.getJson(healthUri),
      throwsA(isA<ApiException>()),
    );
  });
}
