import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:agri_scan_mobile/theme.dart';
import 'package:agri_scan_mobile/screens/dashboard_screen.dart';
import 'package:agri_scan_mobile/screens/crop_camera_screen.dart';
import 'package:agri_scan_mobile/screens/prediction_results_screen.dart';
import 'package:agri_scan_mobile/screens/prediction_history_screen.dart';
import 'package:agri_scan_mobile/screens/robot_drone_monitoring_screen.dart';
import 'package:agri_scan_mobile/screens/settings_screen.dart';
import 'package:agri_scan_mobile/services/notification_service.dart';
import 'package:agri_scan_mobile/services/robot_controller.dart';
import 'package:agri_scan_mobile/services/robot_communication_interface.dart';
import 'package:agri_scan_mobile/services/simulator_robot_communication.dart';
import 'package:agri_scan_mobile/models/prediction_response.dart';

class AgriScanApp extends StatelessWidget {
  const AgriScanApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'AgriScan',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: true,
        colorScheme: ColorScheme.fromSeed(
          seedColor: agriScanPrimaryGreen,
          primary: agriScanPrimaryGreen,
          secondary: agriScanAccentGreen,
          surface: agriScanSurface,
          brightness: Brightness.light,
        ),
        appBarTheme: const AppBarTheme(
          backgroundColor: agriScanPrimaryGreen,
          foregroundColor: Colors.white,
          elevation: 0,
          centerTitle: true,
        ),
        scaffoldBackgroundColor: agriScanSurface,
        cardTheme: const CardThemeData(
          elevation: 2,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.all(Radius.circular(12)),
          ),
        ),
        elevatedButtonTheme: ElevatedButtonThemeData(
          style: ElevatedButton.styleFrom(
            backgroundColor: agriScanPrimaryGreen,
            foregroundColor: Colors.white,
          ),
        ),
        inputDecorationTheme: const InputDecorationTheme(
          filled: true,
          fillColor: Colors.white,
          border: OutlineInputBorder(
            borderRadius: BorderRadius.all(Radius.circular(12)),
            borderSide: BorderSide(color: agriScanDarkGreen),
          ),
          enabledBorder: OutlineInputBorder(
            borderRadius: BorderRadius.all(Radius.circular(12)),
            borderSide: BorderSide(color: agriScanDarkGreen),
          ),
          focusedBorder: OutlineInputBorder(
            borderRadius: BorderRadius.all(Radius.circular(12)),
            borderSide: BorderSide(color: agriScanPrimaryGreen, width: 2),
          ),
        ),
        bottomNavigationBarTheme: const BottomNavigationBarThemeData(
          backgroundColor: Colors.white,
          selectedItemColor: agriScanPrimaryGreen,
          unselectedItemColor: agriScanDarkGreen,
          type: BottomNavigationBarType.fixed,
        ),
      ),
      navigatorKey: NotificationService.navigatorKey,
      home: const AgriScanHome(),
    );
  }
}

/// Main home widget with bottom navigation and IndexedStack.
///
/// Dashboard is the default screen (index 0). IndexedStack preserves screen
/// state across navigation.
class AgriScanHome extends StatefulWidget {
  const AgriScanHome({super.key});

  @override
  State<AgriScanHome> createState() => _AgriScanHomeState();
}

class _AgriScanHomeState extends State<AgriScanHome> {
  int _selectedIndex = 0;
  late final RobotController robotController;
  late final RobotCommunicationInterface robotCommunication;
  late final List<Widget> _screens;

  @override
  void initState() {
    super.initState();
    robotController = RobotController();
    robotCommunication = SimulatorRobotCommunication(controller: robotController);
    _screens = [
      DashboardScreen(robotCommunication: robotCommunication),
      CropCameraScreen(robotCommunication: robotCommunication),
      PredictionResultsScreen(),
      PredictionHistoryScreen(),
      RobotDroneMonitoringScreen(robotCommunication: robotCommunication),
      SettingsScreen(),
    ];
    _setupNotificationTapHandler();
  }

  @override
  void dispose() {
    robotCommunication.dispose();
    robotController.dispose();
    super.dispose();
  }

  /// Registers the notification tap handler so that tapping a prediction
  /// notification navigates to the corresponding result screen.
  void _setupNotificationTapHandler() {
    NotificationService.instance.setOnNotificationTap((payload) {
      if (payload == null) {
        _navigateToHistory();
        return;
      }
      try {
        final data = jsonDecode(payload) as Map<String, dynamic>;
        final prediction = PredictionResponse.fromJson(data);
        if (prediction != null) {
          NotificationService.navigatorKey.currentState?.push(
            MaterialPageRoute(
              builder: (_) => PredictionResultsScreen(prediction: prediction),
            ),
          );
        } else {
          _navigateToHistory();
        }
      } catch (_) {
        _navigateToHistory();
      }
    });
  }

  void _navigateToHistory() {
    NotificationService.navigatorKey.currentState?.push(
      MaterialPageRoute(
        builder: (_) => const PredictionHistoryScreen(),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: IndexedStack(
        index: _selectedIndex,
        children: _screens,
      ),
      bottomNavigationBar: BottomNavigationBar(
        currentIndex: _selectedIndex,
        onTap: (index) => setState(() => _selectedIndex = index),
        items: const [
          BottomNavigationBarItem(
            icon: Icon(Icons.dashboard),
            label: 'Dashboard',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.camera_alt),
            label: 'Crop Camera',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.remove_red_eye),
            label: 'AI Prediction',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.history),
            label: 'History',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.device_hub),
            label: 'Robot/Drone',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.settings),
            label: 'Settings',
          ),
        ],
      ),
    );
  }
}
