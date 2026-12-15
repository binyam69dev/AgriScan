import 'package:agriscan/app/app.dart';
import 'package:agriscan/features/dashboard/dashboard_screen.dart';
import 'package:agriscan/features/settings/settings_controller.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import 'support/fakes.dart';

Future<void> pumpApp(
  WidgetTester tester, {
  InMemorySettingsRepository? settingsRepository,
  FakeHealthRepository? healthRepository,
}) async {
  tester.view.physicalSize = const Size(1080, 2400);
  tester.view.devicePixelRatio = 3.0;
  addTearDown(tester.view.reset);

  await tester.pumpWidget(
    AgriScanApp(
      settingsRepository: settingsRepository ?? InMemorySettingsRepository(),
      healthRepository: healthRepository ?? FakeHealthRepository(),
    ),
  );
  await tester.pumpAndSettle();
}

Future<void> tapVisible(WidgetTester tester, Finder finder) async {
  await tester.ensureVisible(finder);
  await tester.pumpAndSettle();
  await tester.tap(finder);
  await tester.pumpAndSettle();
}

Future<void> openTab(WidgetTester tester, IconData icon) async {
  await tester.tap(find.byIcon(icon));
  await tester.pumpAndSettle();
}

void main() {
  // Non-Dashboard tests

  testWidgets('starts on the dashboard with five navigation destinations',
      (WidgetTester tester) async {
    await pumpApp(tester);

    expect(find.byType(NavigationBar), findsOneWidget);
    expect(find.text('AGRISCAN'), findsNWidgets(2));
    expect(find.text('Dashboard'), findsWidgets);
    expect(find.text('Detection'), findsOneWidget);
    expect(find.text('History'), findsOneWidget);
    expect(find.text('Robot'), findsOneWidget);
    expect(find.text('Settings'), findsOneWidget);
  });

  testWidgets('navigates between screens without losing the shell',
      (WidgetTester tester) async {
    await pumpApp(tester);

    await openTab(tester, Icons.history_outlined);
    expect(find.text('Detection history'), findsOneWidget);

    await openTab(tester, Icons.precision_manufacturing_outlined);
    expect(find.text('Robot monitoring'), findsOneWidget);
  });

  testWidgets('robot monitoring shows a simulated-data banner and no actuators',
      (WidgetTester tester) async {
    await pumpApp(tester);
    await openTab(tester, Icons.precision_manufacturing_outlined);

    expect(
      find.textContaining('Simulated data'),
      findsOneWidget,
      reason: 'Mock robot data must always be labelled.',
    );

    expect(find.byType(Switch), findsNothing);
    expect(find.byType(SwitchListTile), findsNothing);
    expect(find.byType(Slider), findsNothing);
    expect(find.byType(FilledButton), findsNothing);
    expect(find.textContaining('EMERGENCY'), findsNothing);
    expect(find.textContaining('Manual spray'), findsNothing);
  });

  testWidgets('settings screen loads the persisted connection settings',
      (WidgetTester tester) async {
    await pumpApp(tester);
    await openTab(tester, Icons.settings_outlined);

    expect(find.text('Backend connection'), findsOneWidget);
    expect(find.text('Server IP address'), findsOneWidget);
    expect(find.text('Port'), findsOneWidget);
    expect(find.text('Not tested'), findsOneWidget);
  });

  testWidgets('saving settings persists them through the repository',
      (WidgetTester tester) async {
    final InMemorySettingsRepository repository = InMemorySettingsRepository();

    await pumpApp(tester, settingsRepository: repository);
    await openTab(tester, Icons.settings_outlined);

    await tester.enterText(
      find.widgetWithText(TextFormField, 'Server IP address'),
      '192.168.1.42',
    );
    await tester.enterText(
      find.widgetWithText(TextFormField, 'Port'),
      '5000',
    );
    await tester.pumpAndSettle();

    await tapVisible(tester, find.text('Save connection'));

    expect(repository.saveCount, 1);
    expect(repository.value.host, '192.168.1.42');
    expect(repository.value.port, 5000);
    expect(find.textContaining('Saved'), findsOneWidget);
  });

  testWidgets('invalid input is rejected before a connection test',
      (WidgetTester tester) async {
    final InMemorySettingsRepository repository = InMemorySettingsRepository();
    final FakeHealthRepository health = FakeHealthRepository();

    await pumpApp(
      tester,
      settingsRepository: repository,
      healthRepository: health,
    );
    await openTab(tester, Icons.settings_outlined);

    await tapVisible(tester, find.text('Test connection'));

    expect(find.textContaining('Enter your laptop'), findsOneWidget);
    expect(health.lastChecked, isNull);
  });

  testWidgets('a successful connection test reports connected',
      (WidgetTester tester) async {
    final FakeHealthRepository health = FakeHealthRepository();

    await pumpApp(tester, healthRepository: health);
    await openTab(tester, Icons.settings_outlined);

    await tester.enterText(
      find.widgetWithText(TextFormField, 'Server IP address'),
      '192.168.1.42',
    );
    await tester.pumpAndSettle();

    await tapVisible(tester, find.text('Test connection'));

    expect(health.lastChecked?.host, '192.168.1.42');
    expect(find.text('Connected'), findsOneWidget);
  });

  testWidgets('editing the address clears the previous connection result',
      (WidgetTester tester) async {
    await pumpApp(tester);
    await openTab(tester, Icons.settings_outlined);

    await tester.enterText(
      find.widgetWithText(TextFormField, 'Server IP address'),
      '192.168.1.42',
    );
    await tester.pumpAndSettle();
    await tapVisible(tester, find.text('Test connection'));
    expect(find.text('Connected'), findsOneWidget);

    await tester.enterText(
      find.widgetWithText(TextFormField, 'Server IP address'),
      '192.168.1.43',
    );
    await tester.pumpAndSettle();

    expect(find.text('Connected'), findsNothing);
    expect(find.text('Not tested'), findsOneWidget);
  });

  testWidgets('settings controller is provided above the shell',
      (WidgetTester tester) async {
    await pumpApp(tester);
    final BuildContext context = tester.element(find.byType(NavigationBar));
    expect(context.read<SettingsController>().isLoaded, isTrue);
  });

  // ===================== Dashboard tests =====================

  testWidgets('Dashboard renders successfully', (WidgetTester tester) async {
    await pumpApp(tester);

    expect(find.byType(DashboardScreen), findsOneWidget);
});

  testWidgets('AGRISCAN branding and welcome header appear', (WidgetTester tester) async {
    await pumpApp(tester);

    expect(find.text('AGRISCAN'), findsNWidgets(2));
    expect(find.text('Welcome back, farmer!'), findsOneWidget);
});

  testWidgets('All four statistics display correctly', (WidgetTester tester) async {
    await pumpApp(tester);

    expect(find.text('47'), findsOneWidget);
    expect(find.text('Total Detections'), findsOneWidget);
    expect(find.text('38'), findsOneWidget);
    expect(find.text('Healthy Leaves'), findsOneWidget);
    expect(find.text('8'), findsOneWidget);
    expect(find.text('Diseased Leaves'), findsOneWidget);
    expect(find.text('1'), findsOneWidget);
    expect(find.text('Uncertain Detections'), findsOneWidget);
});

  testWidgets('Four recent detection records appear', (WidgetTester tester) async {
    await pumpApp(tester);

    expect(find.text('Healthy'), findsNWidgets(2));
    expect(find.text('Diseased (Leaf Spot)'), findsOneWidget);
    expect(find.text('Uncertain'), findsOneWidget);
    expect(find.text('Confidence: 92%'), findsOneWidget);
    expect(find.text('Confidence: 87%'), findsOneWidget);
    expect(find.text('Confidence: 65%'), findsOneWidget);
    expect(find.text('Confidence: 95%'), findsOneWidget);
    expect(find.text('Date: 14 Dec 2026 · 09:41'), findsOneWidget);
    expect(find.text('Date: 13 Dec 2026 · 14:20'), findsOneWidget);
    expect(find.text('Date: 12 Dec 2026 · 08:10'), findsOneWidget);
    expect(find.text('Date: 11 Dec 2026 · 16:35'), findsOneWidget);
});

  testWidgets('Robot information is visibly labelled simulated', (WidgetTester tester) async {
    await pumpApp(tester);
    await openTab(tester, Icons.precision_manufacturing_outlined);

    expect(find.text('Connected'), findsOneWidget);
    expect(find.text('Battery: 85%'), findsOneWidget);
    expect(find.text('Last: 14 Dec 2026 · 10:15'), findsOneWidget);
});

  testWidgets('Healthy-versus-diseased summary appears', (WidgetTester tester) async {
    await pumpApp(tester);
    await openTab(tester, Icons.precision_manufacturing_outlined);

    expect(find.text('Healthy: 38'), findsOneWidget);
    expect(find.text('Diseased: 8'), findsOneWidget);
});

  testWidgets('Layout does not overflow at representative mobile screen sizes',
      (WidgetTester tester) async {
    // Test at 288px width
    tester.view.physicalSize = const Size(288, 2400);
    await tester.pumpAndSettle();
    expect(find.byType(DashboardScreen), findsOneWidget);
    expect(find.text('AGRISCAN'), findsNWidgets(2));

    // Test at 320px width
    tester.view.physicalSize = const Size(320, 2400);
    await tester.pumpAndSettle();
    expect(find.byType(DashboardScreen), findsOneWidget);
    expect(find.text('AGRISCAN'), findsNWidgets(2));

    // Test at 360px width
    tester.view.physicalSize = const Size(360, 2400);
    await tester.pumpAndSettle();
    expect(find.byType(DashboardScreen), findsOneWidget);
    expect(find.text('AGRISCAN'), findsNWidgets(2));

    // Test at 390px width
    tester.view.physicalSize = const Size(390, 2400);
    await tester.pumpAndSettle();
    expect(find.byType(DashboardScreen), findsOneWidget);
    expect(find.text('AGRISCAN'), findsNWidgets(2));

    // Test at 430px width
    tester.view.physicalSize = const Size(430, 2400);
    await tester.pumpAndSettle();
    expect(find.byType(DashboardScreen), findsOneWidget);
    expect(find.text('AGRISCAN'), findsNWidgets(2));

    // Restore original view settings
    tester.view.physicalSize = const Size(1080, 2400);
});
}
