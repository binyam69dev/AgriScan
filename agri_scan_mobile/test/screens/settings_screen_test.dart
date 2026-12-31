import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:agri_scan_mobile/screens/settings_screen.dart' show kDefaultBackendUrl, kBackendUrlKey, SettingsScreen;

void main() {
  group('SettingsScreen', () {
    late SharedPreferences prefs;

    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      prefs = await SharedPreferences.getInstance();
      await prefs.clear();
    });

    testWidgets('renders backend connection settings', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: SettingsScreen()),
      );

      await tester.pumpAndSettle();

      expect(find.text('Settings'), findsOneWidget);
      expect(find.text('Backend Connection'), findsOneWidget);
      expect(find.text('Backend URL'), findsOneWidget);
    });

    testWidgets('shows default backend URL', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: SettingsScreen()),
      );

      await tester.pumpAndSettle();

      final textField = tester.widget<TextField>(find.byType(TextField).first);
      expect(textField.controller?.text, kDefaultBackendUrl);
    });

    testWidgets('shows check connection button', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: SettingsScreen()),
      );

      await tester.pumpAndSettle();

      expect(find.text('Check Connection'), findsOneWidget);
    });

    testWidgets('shows persistence notice', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: SettingsScreen()),
      );

      await tester.pumpAndSettle();

      expect(find.textContaining('persists'), findsOneWidget);
    });

    testWidgets('loads saved backend URL from shared_preferences', (WidgetTester tester) async {
      await prefs.setString(kBackendUrlKey, 'http://192.168.1.100:8080');

      await tester.pumpWidget(
        MaterialApp(home: SettingsScreen()),
      );

      await tester.pumpAndSettle();

      final textField = tester.widget<TextField>(find.byType(TextField).first);
      expect(textField.controller?.text, 'http://192.168.1.100:8080');
    });

    testWidgets('uses default URL when no saved value exists', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: SettingsScreen()),
      );

      await tester.pumpAndSettle();

      final textField = tester.widget<TextField>(find.byType(TextField).first);
      expect(textField.controller?.text, kDefaultBackendUrl);
    });

    testWidgets('saves URL to shared_preferences when submitted', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: SettingsScreen()),
      );

      await tester.pumpAndSettle();

      await tester.enterText(find.byType(TextField), 'http://custom.example.com:8080');

      await tester.pumpAndSettle();

      await tester.tap(find.text('Check Connection'));
      await tester.pumpAndSettle();

      final savedUrl = prefs.getString(kBackendUrlKey);
      expect(savedUrl, 'http://custom.example.com:8080');
    });

    testWidgets('handles empty URL gracefully when saving', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(home: SettingsScreen()),
      );

      await tester.pumpAndSettle();

      await tester.enterText(find.byType(TextField), '');

      await tester.pumpAndSettle();

      await tester.tap(find.text('Check Connection'));
      await tester.pumpAndSettle();

      final savedUrl = prefs.getString(kBackendUrlKey);
      expect(savedUrl, isNull);
    });
  });
}
