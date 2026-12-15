import 'package:agriscan/core/utils/validators.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('normalizeHost', () {
    test('strips scheme, path and trailing slash', () {
      expect(normalizeHost('http://192.168.1.10:5000/'), '192.168.1.10');
      expect(normalizeHost('https://farm.local/api'), 'farm.local');
      expect(normalizeHost('  192.168.0.5  '), '192.168.0.5');
    });

    test('returns empty string for blank input', () {
      expect(normalizeHost('   '), '');
    });
  });

  group('validateHost', () {
    test('rejects empty input with an actionable message', () {
      expect(validateHost(''), contains('IP address'));
      expect(validateHost(null), contains('IP address'));
    });

    test('accepts IPv4 addresses and hostnames', () {
      expect(validateHost('192.168.1.10'), isNull);
      expect(validateHost('agriscan.local'), isNull);
    });

    test('rejects spaces and malformed hosts', () {
      expect(validateHost('192.168 1.10'), isNotNull);
      expect(validateHost('bad_host!'), isNotNull);
    });
  });

  group('validatePort', () {
    test('accepts ports in range', () {
      expect(validatePort('5000'), isNull);
      expect(validatePort('1'), isNull);
      expect(validatePort('65535'), isNull);
    });

    test('rejects out-of-range and non-numeric ports', () {
      expect(validatePort('0'), isNotNull);
      expect(validatePort('70000'), isNotNull);
      expect(validatePort('abc'), isNotNull);
      expect(validatePort(''), isNotNull);
    });
  });
}
