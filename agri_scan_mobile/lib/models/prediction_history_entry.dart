/// Model class for a locally stored prediction history entry.
///
/// Stores the label, confidence, provider, uncertainty status, timestamp,
/// associated image path, and prediction source from a successful AI
/// prediction API response.
///
/// All fields are optional except [timestamp] and [source]. No fabricated
/// prediction results are produced - entries are created only from actual
/// API responses.
///
/// [source] identifies how the prediction was initiated:
/// - `manual` — user-triggered crop scan from the Flutter app
/// - `robot` — robot/drone autonomous detection (future integration)
///
/// Existing saved history entries without a source field remain readable
/// and default safely to `manual`.
class PredictionHistoryEntry {
  final String? label;
  final double? confidence;
  final String? provider;
  final bool? isUncertain;
  final DateTime timestamp;
  final String? imagePath;
  final String source;

  PredictionHistoryEntry({
    this.label,
    this.confidence,
    this.provider,
    this.isUncertain,
    required this.timestamp,
    this.imagePath,
    this.source = 'manual',
  });

  /// Converts this entry to a JSON map for [shared_preferences] storage.
  Map<String, dynamic> toJson() {
    return {
      'label': label,
      'confidence': confidence,
      'provider': provider,
      'is_uncertain': isUncertain,
      'timestamp': timestamp.toIso8601String(),
      'image_path': imagePath,
      'source': source,
    };
  }

  /// Parses a JSON map into a [PredictionHistoryEntry].
  ///
  /// Returns null if the map is missing required fields or contains
  /// invalid data types. Entries without a [source] field default to
  /// `manual` for backward compatibility with previously saved records.
  static PredictionHistoryEntry? fromJson(Map<String, dynamic>? json) {
    if (json == null) return null;

    final timestampStr = json['timestamp'];
    if (timestampStr == null || timestampStr is! String) return null;

    DateTime timestamp;
    try {
      timestamp = DateTime.parse(timestampStr);
    } on FormatException {
      return null;
    }

    final label = json['label'];
    final confidence = json['confidence'];
    final provider = json['provider'];
    final isUncertain = json['is_uncertain'];
    final imagePath = json['image_path'];
    final sourceValue = json['source'];

    // Validate types.
    if (label != null && label is! String) return null;
    if (confidence != null && confidence is! num) return null;
    if (provider != null && provider is! String) return null;
    if (isUncertain != null && isUncertain is! bool) return null;
    if (imagePath != null && imagePath is! String) return null;

    final String source = sourceValue is String ? sourceValue : 'manual';

    return PredictionHistoryEntry(
      label: label as String?,
      confidence: confidence is num ? confidence.toDouble() : null,
      provider: provider as String?,
      isUncertain: isUncertain as bool?,
      timestamp: timestamp,
      imagePath: imagePath as String?,
      source: source,
    );
  }

  @override
  String toString() {
    return 'PredictionHistoryEntry(label: $label, confidence: $confidence, '
        'provider: $provider, isUncertain: $isUncertain, '
        'timestamp: $timestamp, imagePath: $imagePath)';
  }
}
