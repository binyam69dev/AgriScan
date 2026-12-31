/// Model class for a locally stored prediction history entry.
///
/// Stores the label, confidence, provider, uncertainty status, timestamp,
/// and associated image path from a successful AI prediction API response.
///
/// All fields are optional except [timestamp]. No fabricated prediction
/// results are produced - entries are created only from actual API responses.
class PredictionHistoryEntry {
  final String? label;
  final double? confidence;
  final String? provider;
  final bool? isUncertain;
  final DateTime timestamp;
  final String? imagePath;

  PredictionHistoryEntry({
    this.label,
    this.confidence,
    this.provider,
    this.isUncertain,
    required this.timestamp,
    this.imagePath,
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
    };
  }

  /// Parses a JSON map into a [PredictionHistoryEntry].
  ///
  /// Returns null if the map is missing required fields or contains
  /// invalid data types.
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

    // Validate types.
    if (label != null && label is! String) return null;
    if (confidence != null && confidence is! num) return null;
    if (provider != null && provider is! String) return null;
    if (isUncertain != null && isUncertain is! bool) return null;
    if (imagePath != null && imagePath is! String) return null;

    return PredictionHistoryEntry(
      label: label as String?,
      confidence: confidence is num ? confidence.toDouble() : null,
      provider: provider as String?,
      isUncertain: isUncertain as bool?,
      timestamp: timestamp,
      imagePath: imagePath as String?,
    );
  }

  @override
  String toString() {
    return 'PredictionHistoryEntry(label: $label, confidence: $confidence, '
        'provider: $provider, isUncertain: $isUncertain, '
        'timestamp: $timestamp, imagePath: $imagePath)';
  }
}
