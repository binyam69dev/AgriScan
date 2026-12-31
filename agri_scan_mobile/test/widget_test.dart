import 'package:flutter_test/flutter_test.dart';
import 'package:agri_scan_mobile/app.dart';

void main() {
  testWidgets('AgriScanApp smoke test', (WidgetTester tester) async {
    await tester.pumpWidget(const AgriScanApp());
    expect(find.text('AgriScan'), findsOneWidget);
  });
}
