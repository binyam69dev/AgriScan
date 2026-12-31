import 'package:flutter/material.dart';
import 'package:agri_scan_mobile/app.dart';
import 'package:agri_scan_mobile/services/notification_service.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await NotificationService.instance.initialize();
  runApp(const AgriScanApp());
}
