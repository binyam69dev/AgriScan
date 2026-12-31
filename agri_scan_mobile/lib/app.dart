import 'package:flutter/material.dart';
import 'package:agri_scan_mobile/theme.dart';
import 'package:agri_scan_mobile/screens/dashboard_screen.dart';
import 'package:agri_scan_mobile/screens/crop_camera_screen.dart';
import 'package:agri_scan_mobile/screens/prediction_results_screen.dart';
import 'package:agri_scan_mobile/screens/prediction_history_screen.dart';
import 'package:agri_scan_mobile/screens/robot_drone_monitoring_screen.dart';
import 'package:agri_scan_mobile/screens/settings_screen.dart';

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

  final List<Widget> _screens = const [
    DashboardScreen(),
    CropCameraScreen(),
    PredictionResultsScreen(),
    PredictionHistoryScreen(),
    RobotDroneMonitoringScreen(),
    SettingsScreen(),
  ];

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
