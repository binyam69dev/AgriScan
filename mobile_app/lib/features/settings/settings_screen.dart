import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../core/config/app_config.dart';
import '../../core/constants/app_spacing.dart';
import '../../core/theme/app_colors.dart';
import '../../core/utils/formatters.dart';
import '../../core/utils/validators.dart';
import '../../core/widgets/app_card.dart';
import '../../core/widgets/status_pill.dart';
import '../../data/models/app_settings.dart';
import '../../data/models/backend_connection.dart';
import 'settings_controller.dart';

/// Settings — the first fully functional screen of the app.
///
/// Responsibilities:
/// * collect the Flask server IP address and port
/// * persist them locally
/// * run a real health check against `GET /api/health`
/// * explain clearly what happened (connected, unreachable, which error)
class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final SettingsController controller = context.watch<SettingsController>();

    if (!controller.isLoaded) {
      return const Center(child: CircularProgressIndicator());
    }

    return _SettingsForm(initial: controller.settings);
  }
}

class _SettingsForm extends StatefulWidget {
  const _SettingsForm({required this.initial});

  final AppSettings initial;

  @override
  State<_SettingsForm> createState() => _SettingsFormState();
}

class _SettingsFormState extends State<_SettingsForm> {
  final GlobalKey<FormState> _formKey = GlobalKey<FormState>();
  late final TextEditingController _hostController;
  late final TextEditingController _portController;
  late bool _useHttps;

  @override
  void initState() {
    super.initState();
    _hostController = TextEditingController(text: widget.initial.host);
    _portController = TextEditingController(
      text: widget.initial.port.toString(),
    );
    _useHttps = widget.initial.useHttps;
  }

  @override
  void dispose() {
    _hostController.dispose();
    _portController.dispose();
    super.dispose();
  }

  AppSettings _currentSettings() {
    return AppSettings(
      host: normalizeHost(_hostController.text),
      port: int.tryParse(_portController.text.trim()) ?? 0,
      useHttps: _useHttps,
    );
  }

  Future<void> _save() async {
    if (!(_formKey.currentState?.validate() ?? false)) {
      return;
    }
    FocusScope.of(context).unfocus();
    final AppSettings settings = _currentSettings();
    final bool saved =
        await context.read<SettingsController>().saveSettings(settings);
    if (!mounted) {
      return;
    }
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          saved
              ? 'Saved. The app will use ${settings.baseUrl}.'
              : 'Could not save the connection settings.',
        ),
      ),
    );
  }

  Future<void> _test() async {
    if (!(_formKey.currentState?.validate() ?? false)) {
      return;
    }
    FocusScope.of(context).unfocus();
    await context.read<SettingsController>().testConnection(_currentSettings());
  }

  @override
  Widget build(BuildContext context) {
    final SettingsController controller = context.watch<SettingsController>();
    final TextTheme text = Theme.of(context).textTheme;
    final AppSettings preview = _currentSettings();

    return Form(
      key: _formKey,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(
          AppSpacing.pageGutter,
          AppSpacing.lg,
          AppSpacing.pageGutter,
          AppSpacing.xxl,
        ),
        children: <Widget>[
          AppCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: <Widget>[
                const SectionHeader(
                  title: 'Backend connection',
                  subtitle:
                      'Each teammate runs Flask on their own laptop. Enter that '
                      'laptop\'s address on the same Wi-Fi network.',
                ),
                const SizedBox(height: AppSpacing.lg),
                TextFormField(
                  controller: _hostController,
                  keyboardType: TextInputType.url,
                  autocorrect: false,
                  enableSuggestions: false,
                  textInputAction: TextInputAction.next,
                  validator: validateHost,
                  onChanged: (_) =>
                      context.read<SettingsController>().clearConnectionResult(),
                  style: text.bodyLarge,
                  decoration: const InputDecoration(
                    labelText: 'Server IP address',
                    hintText: '192.168.1.10',
                    prefixIcon: Icon(Icons.lan_outlined),
                    helperText: 'Your laptop\'s Wi-Fi IP — do not use localhost.',
                  ),
                ),
                const SizedBox(height: AppSpacing.lg),
                TextFormField(
                  controller: _portController,
                  keyboardType: TextInputType.number,
                  textInputAction: TextInputAction.done,
                  validator: validatePort,
                  onChanged: (_) =>
                      context.read<SettingsController>().clearConnectionResult(),
                  style: text.bodyLarge,
                  decoration: InputDecoration(
                    labelText: 'Port',
                    hintText: AppConfig.defaultServerPort.toString(),
                    prefixIcon: const Icon(Icons.settings_ethernet_outlined),
                    helperText: 'Flask default is ${AppConfig.defaultServerPort}.',
                  ),
                ),
                const SizedBox(height: AppSpacing.sm),
                SwitchListTile.adaptive(
                  value: _useHttps,
                  onChanged: (bool value) {
                    setState(() => _useHttps = value);
                  },
                  contentPadding: EdgeInsets.zero,
                  title: Text('Use HTTPS', style: text.titleSmall),
                  subtitle: Text(
                    'Off for a local development server. Enable only when the '
                    'backend is served over TLS.',
                    style: text.bodySmall,
                  ),
                  activeThumbColor: AppColors.onPrimary,
                  activeTrackColor: AppColors.primary,
                ),
                const SizedBox(height: AppSpacing.md),
                if (preview.isConfigured && preview.port > 0)
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.symmetric(
                      horizontal: AppSpacing.md,
                      vertical: AppSpacing.sm + 2,
                    ),
                    decoration: BoxDecoration(
                      color: AppColors.surfaceHighest,
                      borderRadius: BorderRadius.circular(AppRadius.md),
                      border: Border.all(color: AppColors.outline),
                    ),
                    child: Row(
                      children: <Widget>[
                        const Icon(
                          Icons.link,
                          size: 16,
                          color: AppColors.textMuted,
                        ),
                        const SizedBox(width: AppSpacing.sm),
                        Expanded(
                          child: Text(
                            preview.baseUrl,
                            style: text.bodySmall?.copyWith(
                              color: AppColors.textSecondary,
                              fontFeatures: const <FontFeature>[
                                FontFeature.tabularFigures(),
                              ],
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                const SizedBox(height: AppSpacing.lg),
                FilledButton.icon(
                  onPressed: controller.isSaving ? null : _save,
                  icon: controller.isSaving
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.save_outlined, size: 18),
                  label: Text(
                    controller.isSaving ? 'Saving…' : 'Save connection',
                  ),
                ),
                const SizedBox(height: AppSpacing.sm + 2),
                OutlinedButton.icon(
                  onPressed: controller.connection.isBusy ? null : _test,
                  icon: controller.connection.isBusy
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.wifi_tethering, size: 18),
                  label: Text(
                    controller.connection.isBusy
                        ? 'Testing connection…'
                        : 'Test connection',
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: AppSpacing.lg),
          _ConnectionStatusCard(connection: controller.connection),
          const SizedBox(height: AppSpacing.lg),
          const _AppInfoCard(),
        ],
      ),
    );
  }
}

class _ConnectionStatusCard extends StatelessWidget {
  const _ConnectionStatusCard({required this.connection});

  final BackendConnection connection;

  @override
  Widget build(BuildContext context) {
    final TextTheme text = Theme.of(context).textTheme;
    final (Color color, IconData icon, String label) = switch (connection.status) {
      BackendStatus.connected => (AppColors.success, Icons.check_circle, 'Connected'),
      BackendStatus.unreachable => (AppColors.danger, Icons.error_outline, 'Unreachable'),
      BackendStatus.checking => (AppColors.info, Icons.sync, 'Checking'),
      BackendStatus.unknown => (AppColors.neutral, Icons.help_outline, 'Not tested'),
    };

    return AppCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Row(
            children: <Widget>[
              Expanded(
                child: Text('API status', style: text.titleMedium),
              ),
              StatusPill(label: label, color: color, icon: icon),
            ],
          ),
          const SizedBox(height: AppSpacing.md),
          Text(
            connection.message ??
                'Run a test to check whether the Flask backend is reachable.',
            style: text.bodyMedium,
          ),
          const SizedBox(height: AppSpacing.md),
          const Divider(),
          const SizedBox(height: AppSpacing.md),
          Row(
            children: <Widget>[
              Expanded(
                child: _StatusMetric(
                  label: 'Latency',
                  value: formatLatency(connection.latency),
                ),
              ),
              Expanded(
                child: _StatusMetric(
                  label: 'Last checked',
                  value: connection.checkedAt == null
                      ? '—'
                      : formatRelativeTime(connection.checkedAt),
                ),
              ),
              Expanded(
                child: _StatusMetric(
                  label: 'Endpoint',
                  value: AppConfig.healthPath,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _StatusMetric extends StatelessWidget {
  const _StatusMetric({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final TextTheme text = Theme.of(context).textTheme;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: <Widget>[
        Text(label.toUpperCase(), style: text.labelSmall),
        const SizedBox(height: 3),
        Text(
          value,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: text.bodyMedium?.copyWith(
            color: AppColors.textPrimary,
            fontWeight: FontWeight.w600,
          ),
        ),
      ],
    );
  }
}

class _AppInfoCard extends StatelessWidget {
  const _AppInfoCard();

  @override
  Widget build(BuildContext context) {
    final TextTheme text = Theme.of(context).textTheme;
    return AppCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Text('Application', style: text.titleMedium),
          const SizedBox(height: AppSpacing.md),
          _InfoRow(label: 'Version', value: AppConfig.displayVersion),
          _InfoRow(label: 'Build', value: AppConfig.buildMode),
          _InfoRow(label: 'Backend', value: 'Flask · ${AppConfig.healthPath}'),
          const SizedBox(height: AppSpacing.sm),
          Text(
            'Detection results and robot data in this build are simulated. The '
            'app never sends commands to the robot hardware.',
            style: text.bodySmall,
          ),
        ],
      ),
    );
  }
}

class _InfoRow extends StatelessWidget {
  const _InfoRow({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final TextTheme text = Theme.of(context).textTheme;
    return Padding(
      padding: const EdgeInsets.only(bottom: AppSpacing.sm),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          SizedBox(
            width: 92,
            child: Text(label, style: text.bodySmall),
          ),
          Expanded(
            child: Text(
              value,
              style: text.bodyMedium?.copyWith(color: AppColors.textPrimary),
            ),
          ),
        ],
      ),
    );
  }
}
