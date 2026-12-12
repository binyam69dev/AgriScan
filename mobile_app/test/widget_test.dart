import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:agriscan/main.dart';

void main() {
  testWidgets('Monitor tab renders all controls and fits cleanly on small screen',
      (WidgetTester tester) async {
    // Test on a compact 360x640 phone screen to ensure no overflow occurs.
    tester.view.physicalSize = const Size(360, 640);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(const AgriScanApp());

    // AppBar and BottomNavigationBar
    expect(find.text('AgriScan'), findsOneWidget);
    expect(find.text('Monitor'), findsOneWidget);
    expect(find.text('Spray Logs'), findsOneWidget);

    // Status strip
    expect(find.text('Connected'), findsOneWidget);
    expect(find.text('78%'), findsOneWidget);
    expect(find.text('85%'), findsOneWidget);

    // Live ESP32-CAM video feed placeholder
    expect(find.text('Live ESP32-CAM Feed'), findsOneWidget);
    expect(find.text('Scanning...'), findsOneWidget);

    // Mode control & buttons
    expect(find.text('Autonomous Mode'), findsOneWidget);
    expect(find.text('Manual Spray'), findsOneWidget);
    expect(find.text('EMERGENCY STOP'), findsOneWidget);
  });

  testWidgets('Mode toggle, Manual Spray, and Emergency Stop interactions work',
      (WidgetTester tester) async {
    await tester.pumpWidget(const AgriScanApp());

    // Toggle Autonomous Mode -> Manual Mode
    await tester.tap(find.byType(SwitchListTile));
    await tester.pump();
    expect(find.text('Manual Mode'), findsOneWidget);

    // Tap Manual Spray -> SnackBar appears
    await tester.tap(find.text('Manual Spray'));
    await tester.pump();
    expect(find.text('Test spray triggered'), findsOneWidget);

    // Tap EMERGENCY STOP -> halted state & warning SnackBar
    await tester.tap(find.text('EMERGENCY STOP'));
    await tester.pump();
    expect(find.text('HALTED'), findsOneWidget);
    expect(find.text('RESUME ROBOT'), findsOneWidget);
    expect(
      find.text('EMERGENCY STOP activated — Robot halted!'),
      findsOneWidget,
    );
  });

  testWidgets('Spray Logs tab displays summary header and 6 mock entries',
      (WidgetTester tester) async {
    await tester.pumpWidget(const AgriScanApp());

    // Switch to Spray Logs tab
    await tester.tap(find.text('Spray Logs'));
    await tester.pumpAndSettle();

    // Summary header metrics
    expect(find.text('Plants Scanned: 142'), findsOneWidget);
    expect(find.text('Diseased / Sprayed: 18'), findsOneWidget);

    // Sample mock log entries
    expect(find.text('Early Blight • 91% confidence'), findsOneWidget);
    expect(find.text('10:42 AM'), findsOneWidget);
    expect(find.text('Sprayed 12ml'), findsNWidgets(2));
    expect(find.text('Healthy - Skipped'), findsNWidgets(2));

    // Scroll to verify the 6th entry is rendered in ListView.builder
    await tester.scrollUntilVisible(
      find.text('Leaf Rust • 89% confidence'),
      200,
      scrollable: find.byType(Scrollable).last,
    );
    expect(find.text('Leaf Rust • 89% confidence'), findsOneWidget);
  });
}
