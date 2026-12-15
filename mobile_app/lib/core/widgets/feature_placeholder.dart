import 'package:material_ui/material_ui.dart';

import '../constants/app_spacing.dart';
import '../theme/app_colors.dart';
import 'app_card.dart';

/// Polished placeholder used by screens that are scheduled for a later stage.
///
/// It keeps the navigation fully explorable without pretending that unfinished
/// features already work.
class FeaturePlaceholder extends StatelessWidget {
  const FeaturePlaceholder({
    super.key,
    required this.icon,
    required this.title,
    required this.description,
    this.bullets = const <String>[],
    this.footer,
  });

  final IconData icon;
  final String title;
  final String description;
  final List<String> bullets;
  final Widget? footer;

  @override
  Widget build(BuildContext context) {
    final TextTheme text = Theme.of(context).textTheme;

    return ListView(
      padding: const EdgeInsets.fromLTRB(
        AppSpacing.pageGutter,
        AppSpacing.lg,
        AppSpacing.pageGutter,
        AppSpacing.xxl,
      ),
      children: <Widget>[
        AppCard(
          padding: const EdgeInsets.all(AppSpacing.xl),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: <Widget>[
              Container(
                width: 52,
                height: 52,
                decoration: BoxDecoration(
                  color: AppColors.primaryContainer,
                  borderRadius: BorderRadius.circular(AppRadius.md),
                  border: Border.all(
                    color: AppColors.primary.withValues(alpha: 0.35),
                  ),
                ),
                child: Icon(icon, color: AppColors.primary, size: 26),
              ),
              const SizedBox(height: AppSpacing.lg),
              Text(title, style: text.headlineSmall),
              const SizedBox(height: AppSpacing.sm),
              Text(description, style: text.bodyMedium),
              const SizedBox(height: AppSpacing.lg),
              const Divider(),
              const SizedBox(height: AppSpacing.md),
              Text('PLANNED FOR THIS SCREEN', style: text.labelSmall),
              const SizedBox(height: AppSpacing.sm),
              ...bullets.map(
                (String item) => Padding(
                  padding: const EdgeInsets.only(bottom: AppSpacing.sm),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: <Widget>[
                      const Padding(
                        padding: EdgeInsets.only(top: 5),
                        child: Icon(
                          Icons.circle,
                          size: 5,
                          color: AppColors.primary,
                        ),
                      ),
                      const SizedBox(width: AppSpacing.sm),
                      Expanded(
                        child: Text(item, style: text.bodyMedium),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
        if (footer != null) ...<Widget>[
          const SizedBox(height: AppSpacing.lg),
          footer!,
        ],
      ],
    );
  }
}
