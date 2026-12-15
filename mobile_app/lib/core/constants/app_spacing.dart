/// Spacing tokens shared across the AgriScan UI.
///
/// Using a small, fixed scale keeps vertical rhythm and padding consistent
/// between screens instead of ad-hoc magic numbers.
abstract final class AppSpacing {
  static const double xs = 4;
  static const double sm = 8;
  static const double md = 12;
  static const double lg = 16;
  static const double xl = 24;
  static const double xxl = 32;

  /// Horizontal page gutter used by every screen.
  static const double pageGutter = 20;
}

/// Corner radius tokens.
abstract final class AppRadius {
  static const double sm = 10;
  static const double md = 14;
  static const double lg = 18;
  static const double xl = 24;
  static const double pill = 999;
}
