import 'dart:convert';
import 'dart:io';

import 'package:path_provider/path_provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:agri_scan_mobile/models/prediction_history_entry.dart';

/// Service for saving, loading, and deleting local prediction history.
///
/// Prediction metadata (label, confidence, provider, uncertainty, timestamp)
/// is stored in shared_preferences. Associated crop images are copied to
/// the app's documents directory using path_provider.
///
/// All data is stored locally only - no cloud sync, no backend writes.
class HistoryService {
  static const String _historyKey = 'agri_scan_prediction_history';

  final SharedPreferences _prefs;

  HistoryService(this._prefs);

  /// Returns the directory where prediction images are stored.
  Future<Directory?> _getImagesDirectory() async {
    try {
      return await getApplicationDocumentsDirectory();
    } on Exception {
      return null;
    }
  }

  /// Copies an image file to the app's private storage and returns its new path.
  ///
  /// Returns null if the image could not be copied.
  Future<String?> _copyImageToAppStorage(File imageFile) async {
    try {
      final dir = await _getImagesDirectory();
      if (dir == null) return null;

      final fileName = 'prediction_${DateTime.now().millisecondsSinceEpoch}.png';
      final target = File('${dir.path}/$fileName');
      await imageFile.copy(target.path);
      return target.path;
    } on Exception {
      return null;
    }
  }

  /// Saves a successful prediction result and its associated image locally.
  ///
  /// [source] identifies how the prediction was initiated: `manual` for
  /// user-triggered scans, `robot` for robot/drone detections (future).
  ///
  /// Returns true on success, false if saving failed (non-fatal - prediction
  /// result is still valid).
  Future<bool> savePrediction({
    required String label,
    required double? confidence,
    required String? provider,
    required bool? isUncertain,
    required File? imageFile,
    String source = 'manual',
  }) async {
    try {
      final entry = PredictionHistoryEntry(
        label: label,
        confidence: confidence,
        provider: provider,
        isUncertain: isUncertain,
        timestamp: DateTime.now(),
        imagePath: imageFile != null
            ? await _copyImageToAppStorage(imageFile)
            : null,
        source: source,
      );

      final existing = _getHistoryList();

      // Prevent duplicate history records when status is polled repeatedly.
      // If the most recent entry has the same label, confidence, provider,
      // uncertainty status, source, and no image, skip saving.
      final lastEntryJson = existing.isNotEmpty ? existing.first : null;
      if (lastEntryJson != null) {
        final lastLabel = lastEntryJson['label'] as String?;
        final lastConfidence = lastEntryJson['confidence'] as num?;
        final lastProvider = lastEntryJson['provider'] as String?;
        final lastIsUncertain = lastEntryJson['is_uncertain'] as bool?;
        final lastSource = lastEntryJson['source'] as String?;
        final lastImagePath = lastEntryJson['image_path'] as String?;

        if (lastLabel == label &&
            lastConfidence == confidence &&
            lastProvider == provider &&
            lastIsUncertain == isUncertain &&
            lastSource == source &&
            lastImagePath == null &&
            imageFile == null) {
          return true; // Duplicate detected - skip saving
        }
      }

      existing.insert(0, entry.toJson());

      final jsonList = existing.map((e) => jsonEncode(e)).toList();
      await _prefs.setStringList(_historyKey, jsonList);
      return true;
    } on Exception {
      return false;
    }
  }

  /// Loads all saved prediction history entries, newest first.
  Future<List<PredictionHistoryEntry>> loadHistory() async {
    try {
      final jsonList = _prefs.getStringList(_historyKey) ?? <String>[];
      final entries = <PredictionHistoryEntry>[];

      for (final jsonStr in jsonList) {
        try {
          final json = jsonDecode(jsonStr) as Map<String, dynamic>?;
          final entry = PredictionHistoryEntry.fromJson(json);
          if (entry != null) entries.add(entry);
        } on Exception {
          // Skip invalid entries
        }
      }

      return entries;
    } on Exception {
      return <PredictionHistoryEntry>[];
    }
  }

  /// Deletes a history entry by index and removes its associated image file.
  ///
  /// Returns true if the entry was deleted successfully.
  Future<bool> deleteEntry(int index) async {
    try {
      final entries = await loadHistory();
      if (index < 0 || index >= entries.length) return false;

      final entry = entries[index];

      // Delete associated image file if it exists
      if (entry.imagePath != null) {
        try {
          final imageFile = File(entry.imagePath!);
          if (await imageFile.exists()) {
            await imageFile.delete();
          }
        } on Exception {
          // Continue with metadata deletion even if image deletion fails
        }
      }

      entries.removeAt(index);
      final jsonList = entries
          .map((e) => jsonEncode(e.toJson()))
          .toList();
      await _prefs.setStringList(_historyKey, jsonList);
      return true;
    } on Exception {
      return false;
    }
  }

  /// Returns the raw history list as a list of JSON maps (newest first).
  List<Map<String, dynamic>> _getHistoryList() {
    final jsonList = _prefs.getStringList(_historyKey) ?? <String>[];
    final result = <Map<String, dynamic>>[];

    for (final jsonStr in jsonList) {
      try {
        final json = jsonDecode(jsonStr);
        if (json is Map<String, dynamic>) result.add(json);
      } on Exception {
        // Skip invalid entries
      }
    }

    return result;
  }

  /// Clears all history entries and deletes all associated image files.
  Future<bool> clearAll() async {
    try {
      final entries = await loadHistory();

      for (final entry in entries) {
        if (entry.imagePath != null) {
          try {
            final imageFile = File(entry.imagePath!);
            if (await imageFile.exists()) {
              await imageFile.delete();
            }
          } on Exception {
            // Continue
          }
        }
      }

      await _prefs.remove(_historyKey);
      return true;
    } on Exception {
      return false;
    }
  }
}
