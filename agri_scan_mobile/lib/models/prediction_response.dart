/// Model class for the AgriScan AI prediction API response.
///
/// Parses and validates the fields returned by `POST /api/predict`:
/// - label: predicted class label (string)
/// - confidence: prediction confidence score (double, 0.0 to 1.0)
///   provider: AI provider identifier (string)
///   is_uncertain: whether the prediction is uncertain (bool)
///
/// No mock or fabricated values are produced. All fields are parsed from
/// the actual API response or left null if unavailable.
class PredictionResponse {
  final String? label;
  final double? confidence;
  final String? provider;
  final bool? isUncertain;

  PredictionResponse({
    this.label,
    this.confidence,
    this.provider,
    this.isUncertain,
  });

  /// Parses a JSON map into a [PredictionResponse].
  ///
  /// Validates field types. Returns null if the map is not a valid
  /// prediction response object.
  static PredictionResponse? fromJson(Map<String, dynamic>? json) {
    if (json == null) return null;

    final label = json['label'];
    final confidence = json['confidence'];
    final provider = json['provider'];
    final isUncertain = json['is_uncertain'];

    // Validate types. Confidence must be a num (int or double).
    if (label != null && label is! String) return null;
    if (confidence != null && confidence is! num) return null;
    if (provider != null && provider is! String) return null;
    if (isUncertain != null && isUncertain is! bool) return null;

    return PredictionResponse(
      label: label as String?,
      confidence: confidence is num ? confidence.toDouble() : null,
      provider: provider as String?,
      isUncertain: isUncertain as bool?,
    );
  }

  @override
  String toString() {
    return 'PredictionResponse(label: $label, confidence: $confidence, '
        'provider: $provider, isUncertain: $isUncertain)';
  }
}
