import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../core/config/app_config.dart';
import '../core/theme/app_theme.dart';
import '../data/repositories/health_repository.dart';
import '../data/repositories/settings_repository.dart';
import '../features/settings/settings_controller.dart';
import 'navigation/app_shell.dart';

/// Root widget.
///
/// Repositories are injected here (with production defaults) which keeps the
/// whole app testable: widget tests can pass fakes without touching the widget
/// tree below.
class AgriScanApp extends StatelessWidget {
  const AgriScanApp({
    super.key,
    this.settingsRepository,
    this.healthRepository,
  });

  final SettingsRepository? settingsRepository;
  final HealthRepository? healthRepository;

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        Provider<SettingsRepository>(
          create: (_) =>
              settingsRepository ?? const SharedPreferencesSettingsRepository(),
        ),
        Provider<HealthRepository>(
          create: (_) => healthRepository ?? ApiHealthRepository(),
        ),
        ChangeNotifierProvider<SettingsController>(
          create: (BuildContext context) => SettingsController(
            settingsRepository: context.read<SettingsRepository>(),
            healthRepository: context.read<HealthRepository>(),
          )..load(),
        ),
      ],
      child: MaterialApp(
        title: AppConfig.appName,
        debugShowCheckedModeBanner: false,
        theme: AppTheme.dark,
        darkTheme: AppTheme.dark,
        themeMode: ThemeMode.dark,
        home: const AppShell(),
      ),
    );
  }
}
