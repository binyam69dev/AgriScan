import 'package:agriscan/core/config/app_config.dart';
import 'package:agriscan/data/models/app_settings.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('AppSettings', () {
    test('defaults to port 5000 and no configured host', () {
      const AppSettings settings = AppSettings();
      expect(settings.port, AppConfig.defaultServerPort);
      expect(settings.host, isEmpty);
      expect(settings.isConfigured, isFalse);
      expect(settings.baseUrl, isEmpty);
    });

    test('builds an http base url from host and port', () {
      const AppSettings settings = AppSettings(host: '192.168.1.10', port: 5000);
      expect(settings.baseUrl, 'http://192.168.1.10:5000');
    });

    test('builds an https base url when enabled', () {
      const AppSettings settings = AppSettings(
        host: 'farm.example.com',
        port: 443,
        useHttps: true,
      );
      expect(settings.baseUrl, 'https://farm.example.com:443');
    });

    test('normalizes a pasted host before building the url', () {
      const AppSettings settings = AppSettings(host: 'http://192.168.1.10/');
      expect(settings.baseUrl, 'http://192.168.1.10:5000');
    });

    test('uriFor appends the api path exactly once', () {
      const AppSettings settings = AppSettings(host: '10.0.0.2');
      expect(
        settings.uriFor('/api/health').toString(),
        'http://10.0.0.2:5000/api/health',
      );
      expect(
        settings.uriFor('api/health').toString(),
        'http://10.0.0.2:5000/api/health',
      );
    });

    test('value equality works for copyWith', () {
      const AppSettings base = AppSettings(host: '192.168.1.10');
      expect(base.copyWith(port: 8080), base.copyWith(port: 8080));
      expect(base.copyWith(port: 8080), isNot(base));
    });
  });
}
