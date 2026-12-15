import 'package:material_ui/material_ui.dart';

import '../../core/theme/app_colors.dart';
import '../../features/dashboard/dashboard_screen.dart';
import '../../features/detection/detection_screen.dart';
import '../../features/history/history_screen.dart';
import '../../features/robot_monitoring/robot_monitoring_screen.dart';
import '../../features/settings/settings_screen.dart';

/// Bottom-navigation shell hosting the five approved screens.
///
/// An [IndexedStack] keeps each screen's state (scroll position, form input)
/// alive while switching tabs.
class AppShell extends StatefulWidget {
  const AppShell({super.key});

  @override
  State<AppShell> createState() => _AppShellState();
}

class _AppShellState extends State<AppShell> {
  int _index = 0;

  static const List<_Destination> _destinations = <_Destination>[
    _Destination('Dashboard', Icons.space_dashboard_outlined, Icons.space_dashboard),
    _Destination('Detection', Icons.center_focus_strong_outlined, Icons.center_focus_strong),
    _Destination('History', Icons.history_outlined, Icons.history),
    _Destination('Robot', Icons.precision_manufacturing_outlined, Icons.precision_manufacturing),
    _Destination('Settings', Icons.settings_outlined, Icons.settings),
  ];

  static const List<Widget> _screens = <Widget>[
    DashboardScreen(),
    DetectionScreen(),
    HistoryScreen(),
    RobotMonitoringScreen(),
    SettingsScreen(),
  ];

  @override
  Widget build(BuildContext context) {
    final TextTheme text = Theme.of(context).textTheme;

    return Scaffold(
      appBar: AppBar(
        toolbarHeight: 72,
        titleSpacing: 20,
        title: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: <Widget>[
            Text(
              'AGRISCAN',
              style: text.labelSmall?.copyWith(
                color: AppColors.primary,
                letterSpacing: 2.4,
                fontWeight: FontWeight.w700,
              ),
            ),
            const SizedBox(height: 2),
            Text(_destinations[_index].label, style: text.titleLarge),
          ],
        ),
      ),
      body: SafeArea(
        top: false,
        child: IndexedStack(index: _index, children: _screens),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (int value) => setState(() => _index = value),
        destinations: <Widget>[
          for (final _Destination destination in _destinations)
            NavigationDestination(
              icon: Icon(destination.icon),
              selectedIcon: Icon(destination.selectedIcon),
              label: destination.label,
              tooltip: destination.label,
            ),
        ],
      ),
    );
  }
}

class _Destination {
  const _Destination(this.label, this.icon, this.selectedIcon);

  final String label;
  final IconData icon;
  final IconData selectedIcon;
}
