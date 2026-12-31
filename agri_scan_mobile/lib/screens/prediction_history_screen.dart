import 'dart:io';

import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:agri_scan_mobile/theme.dart';
import 'package:agri_scan_mobile/widgets/agri_scan_header.dart';
import 'package:agri_scan_mobile/models/prediction_history_entry.dart';
import 'package:agri_scan_mobile/models/prediction_response.dart';
import 'package:agri_scan_mobile/services/history_service.dart';
import 'package:agri_scan_mobile/screens/prediction_results_screen.dart';

/// Prediction History screen - Phase 6.
///
/// Displays saved prediction results from local storage.
/// Users can view details of individual entries or delete them.
/// No historical records are fabricated - all entries come from
/// actual AI prediction API responses saved during use.
class PredictionHistoryScreen extends StatefulWidget {
  const PredictionHistoryScreen({super.key});

  @override
  State<PredictionHistoryScreen> createState() => _PredictionHistoryScreenState();
}

class _PredictionHistoryScreenState extends State<PredictionHistoryScreen> {
  HistoryService? _historyService;
  List<PredictionHistoryEntry> _entries = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _initHistoryService();
  }

  Future<void> _initHistoryService() async {
    final prefs = await SharedPreferences.getInstance();
    final service = HistoryService(prefs);
    final entries = await service.loadHistory();
    if (!mounted) return;
    setState(() {
      _historyService = service;
      _entries = entries;
      _isLoading = false;
    });
  }

  Future<void> _deleteEntry(int index) async {
    if (_historyService == null) return;

    final success = await _historyService!.deleteEntry(index);
    if (!success) return;

    if (!mounted) return;
    setState(() {
      _entries.removeAt(index);
    });
  }

  Future<void> _refreshHistory() async {
    if (_historyService == null) return;
    final entries = await _historyService!.loadHistory();
    if (!mounted) return;
    setState(() {
      _entries = entries;
    });
  }

  String _formatDateTime(DateTime timestamp) {
    return '${timestamp.year}/${timestamp.month.toString().padLeft(2, '0')}/${timestamp.day.toString().padLeft(2, '0')} '
        '${timestamp.hour.toString().padLeft(2, '0')}:${timestamp.minute.toString().padLeft(2, '0')}';
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: const AgriScanHeader(),
      body: _isLoading
          ? const Center(
              child: CircularProgressIndicator(),
            )
          : _entries.isEmpty
              ? _buildEmptyState()
              : _buildHistoryList(),
    );
  }

  Widget _buildEmptyState() {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Image.asset(
            'assets/images/agri_scan_logo.png',
            width: 80,
            height: 80,
          ),
          const SizedBox(height: 24),
          const Text(
            'Prediction History',
            style: TextStyle(
              fontSize: 24,
              fontWeight: FontWeight.bold,
              color: agriScanPrimaryGreen,
            ),
          ),
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Icon(
                    Icons.history,
                    size: 48,
                    color: agriScanAccentGreen,
                  ),
                  const SizedBox(height: 16),
                  const Text(
                    'No prediction history',
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                      color: agriScanDarkGreen,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    'Predictions will appear here after successful AI scans.',
                    style: TextStyle(
                      fontSize: 12,
                      color: agriScanDarkGreen.withOpacity(0.7),
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 24),
          Text(
            'No historical records - complete a crop scan to begin.',
            style: TextStyle(fontSize: 12, color: agriScanDarkGreen.withOpacity(0.7)),
          ),
        ],
      ),
    );
  }

  Widget _buildHistoryList() {
    return RefreshIndicator(
      onRefresh: _refreshHistory,
      child: ListView.builder(
        itemCount: _entries.length,
        itemBuilder: (context, index) {
          final entry = _entries[index];
          return Card(
            margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            child: ListTile(
              leading: entry.imagePath != null && File(entry.imagePath!).existsSync()
                  ? ClipRRect(
                      borderRadius: BorderRadius.circular(8),
                      child: Image.file(
                        File(entry.imagePath!),
                        width: 56,
                        height: 56,
                        fit: BoxFit.cover,
                      ),
                    )
                  : const Icon(
                      Icons.image_not_supported,
                      size: 40,
                      color: agriScanAccentGreen,
                    ),
              title: Text(
                entry.label ?? 'Unknown',
                style: const TextStyle(
                  fontWeight: FontWeight.w600,
                  fontSize: 16,
                ),
              ),
              subtitle: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const SizedBox(height: 4),
                  Text(
                    _formatDateTime(entry.timestamp),
                    style: TextStyle(
                      fontSize: 12,
                      color: agriScanDarkGreen.withOpacity(0.7),
                    ),
                  ),
                  if (entry.confidence != null)
                    Text(
                      'Confidence: ${(entry.confidence! * 100).toStringAsFixed(1)}%',
                      style: TextStyle(
                        fontSize: 12,
                        color: agriScanDarkGreen.withOpacity(0.7),
                      ),
                    ),
                  if (entry.provider != null)
                    Text(
                      'Provider: ${entry.provider}',
                      style: TextStyle(
                        fontSize: 12,
                        color: agriScanDarkGreen.withOpacity(0.7),
                      ),
                    ),
                  if (entry.source != 'manual')
                    Text(
                      'Source: ${entry.source[0].toUpperCase()}${entry.source.substring(1)}',
                      style: TextStyle(
                        fontSize: 12,
                        color: agriScanDarkGreen.withOpacity(0.7),
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  if (entry.isUncertain == true)
                    Text(
                      'Uncertain prediction',
                      style: TextStyle(
                        fontSize: 12,
                        color: Colors.amber.withOpacity(0.8),
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                ],
              ),
              trailing: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  IconButton(
                    icon: const Icon(Icons.visibility, color: agriScanPrimaryGreen),
                    onPressed: () {
                      Navigator.of(context).push(
                        MaterialPageRoute(
                          builder: (_) => PredictionResultsScreen(
                            prediction: _entryToResponse(entry),
                          ),
                        ),
                      );
                    },
                    tooltip: 'View details',
                  ),
                  IconButton(
                    icon: const Icon(Icons.delete, color: Colors.red),
                    onPressed: () => _confirmDelete(index),
                    tooltip: 'Delete',
                  ),
                ],
              ),
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => PredictionResultsScreen(
                      prediction: _entryToResponse(entry),
                    ),
                  ),
                );
              },
            ),
          );
        },
      ),
    );
  }

  Future<void> _confirmDelete(int index) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Delete prediction?'),
        content: const Text('This history entry will be permanently removed.'),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Delete', style: TextStyle(color: Colors.red)),
          ),
        ],
      ),
    );

    if (confirmed == true) {
      await _deleteEntry(index);
    }
  }

  /// Converts a history entry back to a PredictionResponse for display.
  PredictionResponse _entryToResponse(PredictionHistoryEntry entry) {
    return PredictionResponse(
      label: entry.label,
      confidence: entry.confidence,
      provider: entry.provider,
      isUncertain: entry.isUncertain,
    );
  }
}
