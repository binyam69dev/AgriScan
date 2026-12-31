import 'package:flutter/material.dart';
import 'package:agri_scan_mobile/theme.dart';
import 'package:agri_scan_mobile/widgets/agri_scan_header.dart';
import 'package:agri_scan_mobile/models/prediction_response.dart';

/// AI Prediction Results screen — Phase 5.
///
/// Displays actual prediction results returned by the AgriScan AI prediction
/// API: label, confidence, provider, and uncertainty status.
///
/// No mock or fabricated results are shown. All values come from the API
/// response passed via [prediction]. If no prediction is provided, the screen
/// indicates that no result is available.
class PredictionResultsScreen extends StatelessWidget {
  final PredictionResponse? prediction;

  const PredictionResultsScreen({super.key, this.prediction});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: const AgriScanHeader(),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'AI Prediction Results',
                      style: TextStyle(
                        fontSize: 20,
                        fontWeight: FontWeight.bold,
                        color: agriScanPrimaryGreen,
                      ),
                    ),
                    const SizedBox(height: 20),
                    if (prediction == null) ...[
                      const Text(
                        'No prediction result available.',
                        style: TextStyle(
                          fontSize: 14,
                          color: agriScanDarkGreen,
                        ),
                      ),
                      const SizedBox(height: 24),
                    ] else ...[
                      _PredictionContent(prediction: prediction!),
                    ],
                    Align(
                      alignment: Alignment.centerLeft,
                      child: Text(
                        prediction == null
                            ? 'No AI results or disease alerts — prediction service not integrated.'
                            : 'Results are from the AgriScan AI prediction API.',
                        style: TextStyle(
                          fontSize: 12,
                          color: agriScanDarkGreen.withOpacity(0.7),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 24),
            SizedBox(
              width: double.infinity,
              child: OutlinedButton.icon(
                onPressed: () => Navigator.of(context).pop(),
                icon: const Icon(Icons.arrow_back),
                label: const Text('Back to Camera'),
                style: OutlinedButton.styleFrom(
                  foregroundColor: agriScanPrimaryGreen,
                  side: const BorderSide(color: agriScanPrimaryGreen),
                  padding: const EdgeInsets.symmetric(vertical: 16),
                ),
              ),
            ),
            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }
}

/// Displays prediction result fields for a non-null [PredictionResponse].
class _PredictionContent extends StatelessWidget {
  final PredictionResponse prediction;

  const _PredictionContent({required this.prediction});

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _ResultRow(label: 'Label', value: prediction.label ?? '—'),
        const SizedBox(height: 12),
        _ResultRow(
          label: 'Confidence',
          value: prediction.confidence != null
              ? '${(prediction.confidence! * 100).toStringAsFixed(1)}%'
              : '—',
        ),
        const SizedBox(height: 12),
        _ResultRow(label: 'Provider', value: prediction.provider ?? '—'),
        const SizedBox(height: 12),
        _ResultRow(
          label: 'Uncertainty',
          value: prediction.isUncertain == true ? 'Yes' : 'No',
        ),
        const SizedBox(height: 24),
        if (prediction.isUncertain == true)
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: Colors.amber.withOpacity(0.1),
              borderRadius: BorderRadius.circular(8),
              border: Border.all(color: Colors.amber.withOpacity(0.5)),
            ),
            child: const Text(
              'This prediction is uncertain. Consider reviewing the result.',
              style: TextStyle(
                fontSize: 12,
                color: Colors.amber,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
        const SizedBox(height: 16),
      ],
    );
  }
}

class _ResultRow extends StatelessWidget {
  final String label;
  final String value;

  const _ResultRow({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        SizedBox(
          width: 120,
          child: Text(
            label,
            style: TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w600,
              color: agriScanDarkGreen.withOpacity(0.7),
            ),
          ),
        ),
        const SizedBox(width: 16),
        Expanded(
          child: Container(
            padding: const EdgeInsets.symmetric(vertical: 8, horizontal: 12),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(8),
              border: Border.all(color: agriScanAccentGreen.withOpacity(0.3)),
            ),
            child: Text(
              value,
              style: const TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.bold,
                color: agriScanPrimaryGreen,
              ),
            ),
          ),
        ),
      ],
    );
  }
}
