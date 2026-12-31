import 'dart:async';

import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:agri_scan_mobile/theme.dart';
import 'package:agri_scan_mobile/widgets/agri_scan_header.dart';
import 'package:agri_scan_mobile/services/api_service.dart';

/// Default backend URL for the AgriScan Flutter app.
///
/// `10.0.2.2` is the Android emulator's alias for the host machine's
/// `localhost`. This default is used when no saved value exists.
const String kDefaultBackendUrl = 'http://10.0.2.2:5000';

/// Key for storing the backend URL in shared preferences.
const String kBackendUrlKey = 'backend_url';

/// Settings / Backend Connection screen — Phase 4.
///
/// Provides backend URL editing, a health-check action, and connection
/// status display. The URL is persisted in local storage so it survives
/// app restarts. No connection to the Flask backend is made unless the
/// user explicitly taps "Check Connection".
class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  late SharedPreferences _prefs;
  late TextEditingController _urlController;
  String? _connectionStatus;
  bool _isChecking = false;
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _urlController = TextEditingController(text: kDefaultBackendUrl);
    _initPrefs();
  }

  Future<void> _initPrefs() async {
    _prefs = await SharedPreferences.getInstance();
    if (!mounted) return;

    final savedUrl = _prefs.getString(kBackendUrlKey);
    if (!mounted) return;

    setState(() {
      _urlController.text = savedUrl ?? kDefaultBackendUrl;
      _isLoading = false;
    });
  }

  @override
  void dispose() {
    _urlController.dispose();
    super.dispose();
  }

  Future<void> _saveUrl(String url) async {
    final trimmed = url.trim();
    if (trimmed.isEmpty) return;

    try {
      await _prefs.setString(kBackendUrlKey, trimmed);
    } on Object {
      // Persistence failure is non-fatal; the URL is still used in memory.
    }
  }

  Future<void> _checkConnection() async {
    setState(() {
      _isChecking = true;
      _connectionStatus = null;
    });

    final url = _urlController.text.trim();
    await _saveUrl(url);

    final service = ApiService(baseUrl: url);
    final result = await service.checkHealth();
    service.dispose();

    setState(() {
      _isChecking = false;
      if (result is ApiSuccess<String>) {
        _connectionStatus = 'Connected — ${result.data}';
      } else {
        final failure = result as ApiFailure;
        _connectionStatus = 'Error: ${failure.message}';
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    if (_isLoading) {
      return Scaffold(
        appBar: const AgriScanHeader(),
        body: const Center(
          child: CircularProgressIndicator(),
        ),
      );
    }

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
                      'Settings',
                      style: TextStyle(
                        fontSize: 20,
                        fontWeight: FontWeight.bold,
                        color: agriScanPrimaryGreen,
                      ),
                    ),
                    const SizedBox(height: 20),
                    const Text(
                      'Backend Connection',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w600,
                        color: agriScanDarkGreen,
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _urlController,
                      decoration: const InputDecoration(
                        labelText: 'Backend URL',
                        hintText: 'http://10.0.2.2:5000',
                        border: OutlineInputBorder(),
                      ),
                      keyboardType: TextInputType.url,
                      onFieldSubmitted: _saveUrl,
                    ),
                    const SizedBox(height: 16),
                    SizedBox(
                      width: double.infinity,
                      child: ElevatedButton.icon(
                        onPressed: _isChecking ? null : _checkConnection,
                        icon: _isChecking
                            ? const SizedBox(
                                width: 16,
                                height: 16,
                                child: CircularProgressIndicator(strokeWidth: 2),
                              )
                            : const Icon(Icons.check_circle_outline),
                        label: Text(
                          _isChecking
                              ? 'Checking...'
                              : 'Check Connection',
                        ),
                        style: ElevatedButton.styleFrom(
                          backgroundColor: agriScanPrimaryGreen,
                          foregroundColor: Colors.white,
                          padding: const EdgeInsets.symmetric(vertical: 16),
                        ),
                      ),
                    ),
                    if (_connectionStatus != null) ...[
                      const SizedBox(height: 12),
                      Container(
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: _connectionStatus!.startsWith('Connected')
                              ? Colors.green.withOpacity(0.1)
                              : Colors.red.withOpacity(0.1),
                          borderRadius: BorderRadius.circular(8),
                          border: Border.all(
                            color: _connectionStatus!.startsWith('Connected')
                                ? Colors.green.withOpacity(0.5)
                                : Colors.red.withOpacity(0.5),
                          ),
                        ),
                        child: Text(
                          _connectionStatus!,
                          style: TextStyle(
                            fontSize: 12,
                            color: _connectionStatus!.startsWith('Connected')
                                ? Colors.green.shade800
                                : Colors.red.shade800,
                          ),
                        ),
                      ),
                    ],
                    const SizedBox(height: 24),
                    Align(
                      alignment: Alignment.centerLeft,
                      child: Text(
                        'URL is saved in local storage and persists across app restarts.',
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
          ],
        ),
      ),
    );
  }
}
