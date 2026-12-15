import 'package:material_ui/material_ui.dart';

/// AgriScan colour palette.
///
/// The identity is agriculture-inspired green on a deep neutral background:
/// high contrast for outdoor use, restrained surfaces, and a small set of
/// semantic colours reserved for status only.
abstract final class AppColors {
  // Brand
  static const Color primary = Color(0xFF4ADE80);
  static const Color primaryStrong = Color(0xFF22C55E);
  static const Color primaryContainer = Color(0xFF14351F);
  static const Color onPrimary = Color(0xFF05210F);

  // Surfaces
  static const Color background = Color(0xFF0B100D);
  static const Color surface = Color(0xFF131A16);
  static const Color surfaceElevated = Color(0xFF18221D);
  static const Color surfaceHighest = Color(0xFF1F2B24);

  // Lines
  static const Color outline = Color(0xFF27342D);
  static const Color outlineStrong = Color(0xFF3B4C42);

  // Text
  static const Color textPrimary = Color(0xFFEAF3ED);
  static const Color textSecondary = Color(0xFFA6B8AC);
  static const Color textMuted = Color(0xFF6F8378);

  // Semantic status
  static const Color success = Color(0xFF34D399);
  static const Color warning = Color(0xFFFBBF24);
  static const Color danger = Color(0xFFF87171);
  static const Color info = Color(0xFF60A5FA);
  static const Color neutral = Color(0xFF8FA096);
}
